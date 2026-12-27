import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from cube.hardware import Action, Animation, AnimationConfig, Audio, Cube, Drawings, Program, Startup
from cube.hardware import ble, cli, protocol as p

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/latido.yaml"


class EditorTests(unittest.TestCase):
    def test_all_pixels_and_slots(self):
        drawings = Drawings()
        for slot in range(1, 49):
            for i in range(8):
                drawings.set_pixel(slot, i, 7-i)
            self.assertEqual(drawings[slot], bytes.fromhex("01 02 04 08 10 20 40 80"))
        self.assertEqual(drawings.packet(), p.BANK_HEADER + drawings[1]*48)
        drawings.set_pixel(48, 0, 7, False)
        self.assertEqual(drawings.packet()[-1], 0)
        self.assertEqual(drawings[47][-1], 128)

    def test_invalid_inputs(self):
        drawings = Drawings()
        for slot, data in [(0, bytes(8)), (49, bytes(8)), (True, bytes(8)), (1, bytes(9))]:
            with self.assertRaises(ValueError):
                drawings.set(slot, data)
        for args in [(1, 8, 0), (1, 0, -1), (1, 0, 0, 1)]:
            with self.assertRaises(ValueError):
                drawings.set_pixel(*args)
        params = dict(slot=1, start_frame=1, end_frame=1, action=Action.SWEEP)
        self.assertEqual(AnimationConfig(**params).packet(1)[5:8], bytes([1, 1, 4]))
        for field, value in [("slot", 21), ("action", 0), ("end_frame", 49),
                             ("start_frame", 2), ("loops", 0), ("auto_next", 1)]:
            with self.assertRaises(ValueError):
                AnimationConfig(**(params | {field: value}))
        for invalid in [0, 21, True]:
            with self.assertRaises(ValueError):
                AnimationConfig(**params).packet(invalid)

    def test_all_actions_and_twenty_slots(self):
        program = Program()
        for slot in range(20, 0, -1):
            program.animations.set(slot=slot, start_frame=41, end_frame=48,
                                   action=Action((slot-1)%9+1), loops=9, auto_next=True)
        packets = program.packets(include_bank=False)
        self.assertEqual(len(packets), 20)
        self.assertEqual(packets[-1], bytes.fromhex("55 AA 05 07 14 29 30 02 09 14 01 FF"))
        self.assertEqual([msg[7] for msg in packets[:9]], list(range(1, 10)))
        program.active_count = 1
        self.assertTrue(all(msg[9] == 1 for msg in program.packets(include_bank=False)))

    def test_example_round_trip(self):
        program = Program.load(EXAMPLE)
        bank, first, second = program.packets()
        self.assertEqual(bank[5:21], bytes.fromhex("0000247E7E3C1800 66FFFFFF7E3C1800"))
        self.assertEqual(first, bytes.fromhex("55 AA 05 07 01 01 02 05 03 02 01 FF"))
        self.assertEqual(second, bytes.fromhex("55 AA 05 07 02 02 02 02 02 02 01 FF"))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"copy.yaml"
            program.save(path)
            self.assertEqual(Program.load(path).packets(), program.packets())


class SessionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.program = Program.load(EXAMPLE)
        self.channel = SimpleNamespace(uuid=p.CONTROL, properties=["write", "notify"])
        service = SimpleNamespace(uuid=p.SERVICE, characteristics=[self.channel])
        self.client = AsyncMock(address="ABC", services=[service], is_connected=True)
        self.client.__aenter__.return_value = self.client
        self.sent = []

        def write(channel, packet, response):
            self.sent.append(packet)
            if packet == p.IDENTIFY:
                self.client.start_notify.await_args.args[1](channel, p.REPLY + bytes(178))

        self.client.write_gatt_char.side_effect = write
        device = SimpleNamespace(name="CZL-3D8", address="ABC")
        self.scan = self.enterContext(patch.object(ble, "scan", return_value=[(device, device.name, -60)]))
        self.enterContext(patch.object(ble, "BleakClient", return_value=self.client))
        self.enterContext(patch("asyncio.sleep", new_callable=AsyncMock))

    async def test_one_session_distinct_operations(self):
        async with Cube.connect("abc", log=Mock()) as cube:
            await cube.upload(self.program, overwrite=True)
            self.assertEqual(self.sent, [p.IDENTIFY, *self.program.packets()])
            await cube.play_custom()
            await cube.upload_drawings(self.program.drawings, overwrite=True)
            await cube.configure(self.program.animations[2], active_count=2)
            self.assertEqual(self.sent[-3:], [Animation.CUSTOM.value, self.program.drawings.packet(),
                                             self.program.animations[2].packet(2)])
            await cube.mode(Animation.LEGACY)
            await cube.audio(Audio.PLAY_PAUSE)
            await cube.set_startup(Startup.CUSTOM, confirm=True)
            self.assertEqual(self.sent[-3:], [p.LEGACY, bytes.fromhex("55 AA 02 01 01 05"),
                                              bytes.fromhex("55 AA 03 01 03 05")])
        self.scan.assert_awaited_once()
        self.client.stop_notify.assert_awaited_once_with(self.channel)

    async def test_guards_before_write(self):
        async with Cube.connect("ABC", log=Mock()) as cube:
            with self.assertRaises(ValueError):
                await cube.upload(self.program)
            with self.assertRaises(ValueError):
                await cube.upload_drawings(self.program.drawings)
            with self.assertRaises(ValueError):
                await cube.set_startup(Startup.BASIC)
            with self.assertRaises(ValueError):
                await cube.audio(Startup.BASIC)
            self.program.active_count = 3
            with self.assertRaises(ValueError):
                await cube.upload(self.program, overwrite=True)
        self.assertEqual(self.sent, [p.IDENTIFY])

    async def test_cli_preview_and_config_only(self):
        args = SimpleNamespace(command="program", file=EXAMPLE, send=False, play=True,
                               overwrite=False, part="all", device="ABC", timeout=1)
        await cli.run(args, Mock())
        self.scan.assert_not_awaited()
        args.send = True
        with self.assertRaises(ValueError):
            await cli.run(args, Mock())
        self.scan.assert_not_awaited()
        args.part = "animations"
        args.play = False
        await cli.run(args, Mock())
        self.assertEqual(self.sent, [p.IDENTIFY, *self.program.packets(include_bank=False)])

    async def test_failure_does_not_trigger_playback(self):
        args = SimpleNamespace(command="program", file=EXAMPLE, send=True, play=True,
                               overwrite=True, part="all", device="ABC", timeout=1)
        send = self.client.write_gatt_char.side_effect

        def fail_on_second_config(channel, packet, response):
            if packet == self.program.animations[2].packet(2):
                raise TimeoutError()
            send(channel, packet, response)

        self.client.write_gatt_char.side_effect = fail_on_second_config
        with self.assertRaises(TimeoutError):
            await cli.run(args, Mock())
        self.assertEqual(self.sent, [p.IDENTIFY, *self.program.packets()[:2]])
        self.client.stop_notify.assert_awaited_once()
