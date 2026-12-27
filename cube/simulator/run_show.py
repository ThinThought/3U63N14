from __future__ import annotations

import argparse


def add_arguments(parser):
    parser.add_argument("--fps", type=float, default=None, help="Fotogramas por segundo")
    parser.add_argument("--start", type=float, default=0.0, help="Inicio en segundos")
    parser.add_argument("--end", type=float, default=None, help="Fin en segundos")
    parser.add_argument("--step", type=float, default=None, help="Paso en segundos")
    parser.add_argument("--print", dest="do_print", action="store_true", help="Mostrar clips por fotograma")
    parser.add_argument("--visualize", action="store_true", help="Abrir vista previa 3D")


def main():
    parser = argparse.ArgumentParser()
    add_arguments(parser)
    simulate(parser.parse_args())


def simulate(args):
    import numpy as np

    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation

    from cube.simulator.demo_show import build_demo_show
    from cube.core.render import render_frame, render_points



    show = build_demo_show()
    fps = args.fps if args.fps is not None else show.fps
    if fps <= 0:
        raise SystemExit("FPS debe ser positivo")
    step = args.step if args.step is not None else 1.0 / fps
    if step <= 0:
        raise SystemExit("FPS y paso deben ser positivos")
    t_end = args.end if args.end is not None else show.duration
    debug_last = ""
    print(f"Config YAML: {show.meta.get('config_loaded', False)} -> {show.meta.get('config_path', 'n/a')}")

    if args.visualize:
        n = 8
        scene_scale = float(show.meta.get("scene_scale", 1.0))
        jitter_amp = float(show.meta.get("jitter_amp", 0.04))
        samples_per_voxel = int(show.meta.get("samples_per_voxel", 1))
        fig = plt.figure(figsize=(10, 5))
        ax_real = fig.add_subplot(121, projection="3d")
        ax_vox = fig.add_subplot(122, projection="3d")

        for ax in (ax_real, ax_vox):
            ax.set_box_aspect((1, 1, 1))
            ax.set_xticks([])
            ax.set_yticks([])
            ax.set_zticks([])

        ax_real.set_title("Rango real (escala reducida)")
        ax_vox.set_title("Voxelizado 8x8x8")

        ax_real.set_xlim(-scene_scale, scene_scale)
        ax_real.set_ylim(-scene_scale, scene_scale)
        ax_real.set_zlim(-scene_scale, scene_scale)

        ax_vox.set_xlim(0, n - 1)
        ax_vox.set_ylim(0, n - 1)
        ax_vox.set_zlim(0, n - 1)

        scat_real = ax_real.scatter([], [], [], s=10, c=[], cmap="viridis", vmin=0.0, vmax=1.0)

        grid_res = 18
        lin = np.linspace(-scene_scale, scene_scale, grid_res, dtype=np.float32)
        gx, gy, gz = np.meshgrid(lin, lin, lin, indexing="ij")
        preview_points = np.stack([gx, gy, gz], axis=-1).reshape(-1, 3)

        def update(frame_idx: int):
            nonlocal debug_last
            t = args.start + frame_idx * step
            if t > t_end + 1e-6:
                return ()
            if args.do_print or args.visualize:
                active_names = [c.name for c in show.clips if c.start <= t <= c.end]
                msg = f"t={t:6.2f}s active={', '.join(active_names) if active_names else 'none'}"
                if msg != debug_last:
                    print(msg)
                    debug_last = msg
            frame = render_frame(
                show,
                t,
                n=n,
                scene_scale=scene_scale,
                jitter_amp=jitter_amp,
                samples_per_voxel=samples_per_voxel,
            )
            intensities = render_points(show, t, preview_points)
            mask = intensities > 0.05
            if np.any(mask):
                pts = preview_points[mask]
                scat_real._offsets3d = (pts[:, 0], pts[:, 1], pts[:, 2])
                scat_real.set_array(intensities[mask])
            else:
                scat_real._offsets3d = ([], [], [])
                scat_real.set_array(np.array([], dtype=np.float32))

            ax_vox.cla()
            ax_vox.set_title(f"Voxelizado 8x8x8 (t={t:5.2f}s)")
            ax_vox.set_box_aspect((1, 1, 1))
            ax_vox.set_xticks([])
            ax_vox.set_yticks([])
            ax_vox.set_zticks([])
            ax_vox.set_xlim(0, n - 1)
            ax_vox.set_ylim(0, n - 1)
            ax_vox.set_zlim(0, n - 1)
            active = frame > 0.0
            if np.any(active):
                colors = np.zeros((n, n, n, 4), dtype=np.float32)
                colors[..., 2] = 1.0
                colors[..., 3] = 0.9
                ax_vox.voxels(active, facecolors=colors, edgecolor="0.2", linewidth=0.2)
            return (scat_real,)

        frames = int(np.floor((t_end - args.start) / step)) + 1
        anim = FuncAnimation(fig, update, frames=frames, interval=1000 / fps, blit=False)
        plt.show()
        return

    t = args.start
    while t <= t_end + 1e-6:
        frame = render_frame(
            show,
            t,
            n=8,
            scene_scale=float(show.meta.get("scene_scale", 1.0)),
            jitter_amp=float(show.meta.get("jitter_amp", 0.04)),
            samples_per_voxel=int(show.meta.get("samples_per_voxel", 1)),
        )
        if args.do_print:
            active_names = [c.name for c in show.clips if c.start <= t <= c.end]
            msg = f"t={t:6.2f}s active={', '.join(active_names) if active_names else 'none'}"
            if msg != debug_last:
                print(msg)
                debug_last = msg
        t += step


if __name__ == "__main__":
    main()
