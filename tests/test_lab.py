import csv
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import numpy as np

from cube.experiments import lab, measure
from cube.hardware import protocol as p


class Plans(unittest.TestCase):
    def test_walk(self):
        coords = []
        for step in lab.walk():
            if len(step.packet) == 389:
                bank = step.packet[5:]
            elif len(step.packet) == 12 and step.packet[7] == 4:
                first, last = step.packet[5:7]
                block = bank[8*(first-1):8*last]
                self.assertEqual(len(block),64)
                self.assertEqual(sum(b.bit_count() for b in block),1)
                j = next(i for i,b in enumerate(block) if b)
                coords.append((j//8, 8-block[j].bit_length(), j%8))
        self.assertEqual(coords, [(x,y,z) for z in range(8) for y in range(8) for x in range(8)])

    def test_walk_actions(self):
        for action in range(10):
            for depth, count in [(False,512),(True,8)]:
                steps = list(lab.walk(depth, action=action, seconds=.5))
                configs = [s for s in steps[:-3] if len(s.packet)==12]
                self.assertEqual(len(configs), count)
                self.assertTrue(all(s.packet[7]==action for s in configs))
                self.assertEqual(steps[-4].seconds, .5)
                self.assertEqual(steps[-2].packet, p.FRONT)

    def test_front_bank_only(self):
        steps = list(lab.walk(action=5, front=True))
        self.assertEqual([s.packet for s in steps[1:3]], [p.FRONT, p.Animation.CUSTOM.value])
        self.assertEqual([s.packet for s in steps[:1]+steps[3:-3]],
                         [p.pattern_bank((y,z)) for z in range(8) for y in range(8)])

    def test_mode(self):
        self.assertEqual(lab.candidates({"BASIC":[b"aa", b"ab"]*2, "MUSIC":[b"cc"]*2}), [0])

    def test_cold(self):
        steps = list(lab.cold())
        self.assertEqual(steps[0].packet, p.IDENTIFY)
        modes = {step.packet for step in steps if len(step.packet) == 6}
        self.assertEqual(modes, {a.value for a in p.Animation} | {p.LEGACY})
        banks = [s.packet for s in steps if len(s.packet) == 389]
        self.assertEqual(len(banks), 3)
        self.assertEqual(banks[0], banks[1])
        self.assertEqual([i for i,(a,b) in enumerate(zip(banks[1],banks[2])) if a!=b], [24])
        trials = [i for i,s in enumerate(steps) if "solo configuración" in s.name]
        self.assertEqual(sorted(steps[i].packet[7] for i in trials), list(range(10)))
        for i in trials:
            self.assertEqual(steps[i].packet[5:7], bytes([4,11]))
            self.assertEqual(steps[i+1].packet, p.Animation.CUSTOM.value)
            self.assertEqual(steps[i+2].packet, p.IDENTIFY)
        self.assertEqual(banks[-1][5:13], bytes(8))
        self.assertEqual(steps[-2].packet, p.FRONT)
        self.assertEqual(steps[-1].packet, p.Animation.CUSTOM.value)

    def test_layers(self):
        bank, config, mode = lab.layers()
        self.assertEqual(bank.packet, p.BANK_HEADER + bytes.fromhex(
            "00 3C 00 00 00 00 00 00 00 00 00 00 00 00 3C 00") + bytes(368))
        self.assertEqual(config.packet, bytes.fromhex("55 AA 05 07 01 01 02 04 01 01 02 FF"))
        self.assertEqual(mode.packet, p.Animation.CUSTOM.value)

        for action in range(10):
            other, cfg, play = lab.layers(action)
            self.assertEqual(other.packet, bank.packet)
            self.assertEqual(play.packet, mode.packet)
            self.assertEqual(cfg.packet, config.packet[:7] + bytes([action]) + config.packet[8:])

    def test_sweep(self):
        steps = list(lab.sweep())
        self.assertEqual(len(steps[0].packet), 389)
        self.assertEqual([i for i,s in enumerate(steps) if s.packet == p.Animation.CUSTOM.value],
                         [2, len(steps)-1])
        for step, expected in zip(steps[4:-2:2], [[0],list(range(8)),[0],[3],[7]], strict=True):
            start,end,action = step.packet[5:8]
            self.assertEqual(action, 4)
            bank = steps[0].packet
            self.assertEqual([i for i in range(end-start+1)
                              if any(bank[5+8*(start+i-1):5+8*(start+i)])], expected)

    def test_webcam(self):
        steps = list(lab.webcam())
        bank = steps[0].packet
        self.assertEqual(len(bank), 389)
        self.assertEqual(bank[:13], p.pattern_bank()[:13])
        self.assertEqual(sum(len(s.packet)==389 for s in steps), 1)
        self.assertEqual(steps[-2].packet, p.FRONT)
        self.assertEqual(steps[-1].packet, p.Animation.CUSTOM.value)
        trials = []
        for step in steps:
            if len(step.packet) != 12:
                continue
            first, last, action = step.packet[5:8]
            if first != last:
                self.assertEqual(last-first, 7)
                block = [bank[5+i*8:13+i*8] for i in range(first-1,last)]
                trials.append((action, block))
        self.assertEqual([a for a,_ in trials], [5]*4+[4]*4+[8]*4)
        for start in (0,4,8):
            a,b,c,d = [block for _,block in trials[start:start+4]]
            self.assertEqual(b, a[::-1])
            self.assertEqual([row.index(60) for row in a], list(range(8)))
            self.assertEqual(c, [a[3]]+[bytes(8)]*7)
            self.assertEqual(d, c[::-1])

    def test_video(self):
        steps = list(lab.video())
        self.assertEqual(steps[0].packet[5:13], bytes(8))
        self.assertEqual(steps[-2].packet, p.FRONT)
        self.assertEqual(steps[-1].packet, p.Animation.CUSTOM.value)

    @unittest.skipUnless(find_spec("av"), "uv run --extra video")
    def test_movie(self):
        import av
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"test.mkv"
            with av.open(str(path), "w") as out:
                stream = out.add_stream("ffv1", rate=25)
                stream.width = stream.height = 32
                stream.pix_fmt = "bgr0"
                for color in np.eye(3,dtype=np.uint8)*200:
                    image = np.full((32,32,3),color,dtype=np.uint8)
                    out.mux(stream.encode(av.VideoFrame.from_ndarray(image, format="rgb24")))
                out.mux(stream.encode())
            self.assertTrue(measure.measure(path,None,3).exists())
            with measure.measure(path,[(10,10)],3).open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual([float(r["seconds"]) for r in rows],[0,.04,.08])
            for row,channel in zip(rows,"rgb",strict=True):
                self.assertEqual(float(row[channel]),1)


class Transport(unittest.IsolatedAsyncioTestCase):
    async def test_probe(self):
        channel = SimpleNamespace(uuid=p.CONTROL, properties=["write","notify"])
        client = SimpleNamespace(services=[SimpleNamespace(uuid=p.SERVICE,characteristics=[channel])],
                                 is_connected=True, stop_notify=AsyncMock(), start_notify=AsyncMock())
        events = []

        async def write(_, packet, response):
            if packet == p.IDENTIFY:
                client.start_notify.call_args.args[1](channel, p.REPLY + bytes(178))

        client.write_gatt_char = AsyncMock(side_effect=write)
        with patch("asyncio.sleep", new_callable=AsyncMock):
            await lab.execute(client, list(lab.probe()), lambda i,k,**data: events.append((k,data)))
            self.assertEqual(sum(k=="RX" and d["size"]==182 for k,d in events),8)
            events.clear()
            client.write_gatt_char.reset_mock()
            with patch("builtins.print"):
                await lab.execute(client, list(lab.cold()), lambda i,k,**data: events.append((k,data)))
            packets = [call.args[1] for call in client.write_gatt_char.await_args_list]
            self.assertEqual(packets, [p.IDENTIFY] + [step.packet for step in lab.cold()])
            self.assertEqual(packets[:2], [p.IDENTIFY]*2)
            self.assertEqual(sum(k=="RX" for k,_ in events), 19)
            client.write_gatt_char = AsyncMock()
            with self.assertRaises(TimeoutError):
                await lab.execute(client,list(lab.probe()),lambda *a,**kw: None)
            client.write_gatt_char.assert_awaited_once()


class Navigation(unittest.TestCase):
    def test_only_bank(self):
        from cube.experiments.navigate import commands
        steps = commands("p 5 3", True)
        self.assertEqual([s.packet for s in steps], [p.pattern_bank((5, 3))])
        for line in ["p 8 3", "0", "10", "p -1 0"]:
            with self.assertRaises(ValueError):
                commands(line, True)
        for line in ["blank", "p 3 3"]:
            with self.assertRaises(ValueError):
                commands(line, False)

    def test_actions_and_modes(self):
        from cube.experiments.navigate import commands
        for mode in p.Animation:
            self.assertEqual(commands(mode.name.lower(),False)[0].packet, mode.value)
        for i in range(1,10):
            config, select = commands(f"{i:02}",False)
            self.assertEqual(config.packet[6:8],bytes([8 if i==4 else 1,i]))
            self.assertEqual(select.packet,p.Animation.CUSTOM.value)

    def test_experimental_zero(self):
        from cube.experiments.navigate import commands
        config, select = commands("00", False)
        self.assertEqual(config.packet, p.FRONT[:7] + bytes([0]) + p.FRONT[8:])
        self.assertEqual(select.packet, p.Animation.CUSTOM.value)
