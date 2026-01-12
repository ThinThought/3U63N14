import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

# --------- Config del cubo ----------
N = 8                 # tamaño del cubo: N x N x N
FPS = 30               # frames por segundo (visual)
DURATION_S = 4         # duración de la animación
TOTAL_FRAMES = FPS * DURATION_S

# --------- Modelo de frame ----------
# Un frame es un array (N,N,N,3) con RGB en [0..1]
def empty_frame(n: int) -> np.ndarray:
    return np.zeros((n, n, n, 3), dtype=np.float32)

def clamp01(x: np.ndarray) -> np.ndarray:
    return np.clip(x, 0.0, 1.0)

# --------- Coreografía 1: esfera (pelota) que crece ----------
def growing_ball_frame(t: float, n: int) -> np.ndarray:
    """
    t: tiempo normalizado [0..1]
    """
    frame = empty_frame(n)

    # centro del cubo (en coordenadas de voxel)
    cx = (n - 1) / 2.0
    cy = (n - 1) / 2.0
    cz = (n - 1) / 2.0

    # radio crece de 0 a ~la mitad del cubo
    max_r = (n - 1) * 0.55
    r = t * max_r

    # malla de coordenadas
    xs, ys, zs = np.meshgrid(
        np.arange(n), np.arange(n), np.arange(n),
        indexing="ij"
    )

    dist = np.sqrt((xs - cx)**2 + (ys - cy)**2 + (zs - cz)**2)

    # "grosor" del borde y relleno suave
    # Puedes escoger: esfera sólida o solo “cáscara”.
    solid = True

    if solid:
        mask = dist <= r
        # intensidad más alta cerca del borde para dar sensación de volumen
        intensity = np.zeros_like(dist, dtype=np.float32)
        inside = dist[mask]
        # gradiente: centro más suave, borde más brillante
        intensity[mask] = 0.25 + 0.75 * (inside / (r + 1e-6))
    else:
        shell = 0.6  # grosor
        mask = (dist >= r - shell) & (dist <= r + shell)
        intensity = np.zeros_like(dist, dtype=np.float32)
        intensity[mask] = 1.0

    # Color: turquesa hacia azul con el tiempo (tú aquí “pintas la danza”)
    base = np.array([0.2, 1.0, 0.9], dtype=np.float32)   # aqua
    target = np.array([0.2, 0.5, 1.0], dtype=np.float32) # azul
    rgb = (1 - t) * base + t * target

    # aplicar color * intensidad
    frame[mask] = clamp01(intensity[mask][..., None] * rgb[None, None, None, :])

    return frame

# --------- Render: 3D scatter ----------
fig = plt.figure()
ax = fig.add_subplot(111, projection="3d")

ax.set_xlim(0, N-1)
ax.set_ylim(0, N-1)
ax.set_zlim(0, N-1)
ax.set_box_aspect((1, 1, 1))
ax.set_xticks([])
ax.set_yticks([])
ax.set_zticks([])
ax.set_title("Estrella de Eu · Simulador LED Cube")

scat = ax.scatter([], [], [], s=40)

def update(frame_idx: int):
    t = frame_idx / (TOTAL_FRAMES - 1)
    frame = growing_ball_frame(t, N)

    # sacar voxels activos
    active = np.where(np.any(frame > 0, axis=-1))
    xs, ys, zs = active
    colors = frame[xs, ys, zs]

    # actualizar scatter
    if len(xs) == 0:
        scat._offsets3d = ([], [], [])
        scat.set_color([])
    else:
        scat._offsets3d = (xs, ys, zs)
        scat.set_color(colors)

    return (scat,)

ani = FuncAnimation(
    fig,
    update,
    frames=TOTAL_FRAMES,
    interval=1000 / FPS,
    blit=False
)

plt.show()
