import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from cube.hardware import ble, protocol


class ProtocolTests(unittest.TestCase):
    def test_query(self):
        self.assertEqual(protocol.IDENTIFY, b"\x55\xaa\x01\x00\x01")

    def test_exact_reply(self):
        reply = bytes.fromhex("AA 55 01 01")
        self.assertTrue(protocol.identified(reply))
        for packet in (b"", reply[:-1], reply + b"\x00", protocol.IDENTIFY):
            self.assertFalse(protocol.identified(packet))

    def test_selection(self):
        cube = SimpleNamespace(name="CZL-3D8", address="ABC")
        rows = [(cube, cube.name, -60)]
        self.assertIs(ble.select(rows, "abc"), cube)
        with self.assertRaises(ValueError):
            ble.select(rows * 2, None)
        with self.assertRaises(ValueError):
            ble.select(rows, "DEF")
        for name in ("CZL-AUDI0", "CZL-AUDIO", "CZL-3D8-other"):
            with self.assertRaises(ValueError):
                ble.select([(cube, name, -50)], "ABC")


class TransportTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.channel = SimpleNamespace(uuid=protocol.CONTROL, properties=["notify", "write"])
        service = SimpleNamespace(uuid=protocol.SERVICE, characteristics=[self.channel])
        self.client = AsyncMock(services=[service], is_connected=True)

    async def test_exchange(self):
        def write(*args, **kwargs):
            callback = self.client.start_notify.await_args.args[1]
            callback(self.channel, bytearray(protocol.REPLY))

        self.client.write_gatt_char.side_effect = write
        log = []
        await asyncio.wait_for(ble.identify(self.client, log.append), 1)
        self.client.write_gatt_char.assert_awaited_once_with(
            self.channel, protocol.IDENTIFY, response=True
        )
        self.assertEqual(log, ["TX 55 AA 01 00 01", "RX AA 55 01 01", "Identificación confirmada"])
        self.client.stop_notify.assert_awaited_once_with(self.channel)

    async def test_timeout(self):
        with self.assertRaises(TimeoutError):
            await asyncio.wait_for(ble.identify(self.client, list().append), 0.1)
        self.client.stop_notify.assert_awaited_once_with(self.channel)

    async def test_refuse_wrong_channel(self):
        self.channel.uuid = "fff3"
        with self.assertRaises(ValueError):
            await ble.identify(self.client, list().append)
        self.client.write_gatt_char.assert_not_awaited()

    async def test_refuse_missing_notify(self):
        self.channel.properties = ["write"]
        with self.assertRaises(ValueError):
            await ble.identify(self.client, list().append)
        self.client.write_gatt_char.assert_not_awaited()

    async def test_music_after_identification(self):
        def write(_, packet, **kwargs):
            if packet == protocol.IDENTIFY:
                self.client.start_notify.await_args.args[1](self.channel, protocol.REPLY)

        self.client.write_gatt_char.side_effect = write
        await asyncio.wait_for(
            ble.identify(self.client, list().append, protocol.Animation.MUSIC), 2
        )
        packets = [call.args[1] for call in self.client.write_gatt_char.await_args_list]
        self.assertEqual(packets, [protocol.IDENTIFY, bytes.fromhex("55 AA 02 01 0D 05")])

    async def test_bad_reply_blocks_animation(self):
        def write(*args, **kwargs):
            self.client.start_notify.await_args.args[1](self.channel, b"\xaa\x55\x01")

        self.client.write_gatt_char.side_effect = write
        with self.assertRaises(TimeoutError):
            await asyncio.wait_for(
                ble.identify(self.client, list().append, protocol.Animation.NEXT), 0.1
            )
        self.client.write_gatt_char.assert_awaited_once_with(
            self.channel, protocol.IDENTIFY, response=True
        )

    async def test_front_bank_order(self):
        def reply(_, packet, **kwargs):
            if packet == protocol.IDENTIFY:
                self.client.start_notify.await_args.args[1](self.channel, protocol.REPLY)

        self.client.write_gatt_char.side_effect = reply
        bank = protocol.pattern_bank((3, 3))
        with patch("cube.hardware.ble.asyncio.sleep", new_callable=AsyncMock):
            await asyncio.wait_for(
                ble.identify(self.client, list().append, protocol.Animation.CUSTOM, bank=bank), 1
            )
        packets = [call.args[1] for call in self.client.write_gatt_char.await_args_list]
        self.assertEqual(packets, [
            protocol.IDENTIFY, bank, bytes.fromhex("55 AA 05 07 01 01 01 05 01 01 02 FF"),
            bytes.fromhex("55 AA 02 01 0E 05")
        ])

    async def test_extended_requires_selected_uuid(self):
        self.client.address = "ABC"

        def reply(*args, **kwargs):
            self.client.start_notify.await_args.args[1](self.channel, protocol.REPLY + bytes(178))

        self.client.write_gatt_char.side_effect = reply
        for identifier in (None, "DEF"):
            with self.assertRaises(TimeoutError):
                await asyncio.wait_for(
                    ble.identify(self.client, list().append, pinned_id=identifier), 0.1
                )
        await asyncio.wait_for(
            ble.identify(self.client, list().append, pinned_id="abc"), 1
        )


class PatternTests(unittest.TestCase):
    def test_blank(self):
        self.assertEqual(protocol.pattern_bank(), bytes.fromhex("55 AA 04 FF 01") + bytes(384))

    def test_pixel(self):
        for x in range(8):
            for y in range(8):
                payload = protocol.pattern_bank((x, y))[5:]
                self.assertEqual(len(payload), 384)
                self.assertEqual(payload[y], 128 >> x)
                self.assertEqual(sum(b.bit_count() for b in payload), 1)

    def test_bounds(self):
        for pixel in [(-1, 0), (0, 8)]:
            with self.assertRaises(ValueError):
                protocol.pattern_bank(pixel)

    def test_two_points_and_face(self):
        pair = protocol.pattern_bank((1, 3), (5, 3))
        self.assertEqual(pair[5:], bytes(3) + b"\x44" + bytes(380))
        face = protocol.pattern_bank(*[(x, y) for x in range(8) for y in range(8)])
        self.assertEqual(face[5:], b"\xff" * 8 + bytes(376))

    def test_rise_only_changes_action(self):
        self.assertEqual(protocol.RISE, protocol.FRONT[:7] + b"\x02" + protocol.FRONT[8:])

    def test_pattern_actions(self):
        for action in range(10):
            packet = protocol.effect_packet(action=action, loops=3)
            self.assertEqual(packet, bytes.fromhex(f"55 AA 05 07 01 01 01 {action:02} 03 01 02 FF"))
        for invalid in [-1, 10, True]:
            with self.assertRaises(ValueError):
                protocol.effect_packet(action=invalid)

    def test_loops(self):
        self.assertEqual(protocol.effect_packet(rise=False), protocol.FRONT)
        self.assertEqual(protocol.effect_packet(rise=True, loops=9),
                         bytes.fromhex("55 AA 05 07 01 01 01 02 09 01 02 FF"))
        for invalid in (0, 10):
            with self.assertRaises(ValueError):
                protocol.effect_packet(rise=True, loops=invalid)
