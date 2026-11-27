import os
import math
import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *

from Carro import Carro
from City import City
from objloader import OBJ
from ModeloCiudad import ModeloCiudad

os.chdir(os.path.dirname(os.path.abspath(__file__)))

WIDTH = 1400
HEIGHT = 800
camera_angle = 45.0
camera_radius = 315.0
camera_height = 240.0
fovy = 43.0
znear = 0.5
zfar = 950
aspect = WIDTH / HEIGHT
hora = 0.0
show_axes = False


def camera():
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    angle = math.radians(camera_angle)
    gluLookAt(camera_radius * math.sin(angle), camera_height, camera_radius * math.cos(angle),
              0, -25, 0,
              0, 1, 0)


def background():
    glDisable(GL_DEPTH_TEST)
    glDisable(GL_LIGHTING)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    glOrtho(0, WIDTH, 0, HEIGHT, -1, 1)

    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    glBegin(GL_QUADS)
    glColor3f(.62 - hora, .44 - hora, .44 - hora)
    glVertex2f(0, 0)
    glVertex2f(WIDTH, 0)
    glColor3f(.35, .29, .36)
    glVertex2f(WIDTH, HEIGHT)
    glVertex2f(0, HEIGHT)
    glEnd()

    # Sol circular
    glColor3f(.99 - hora, .73 - hora, .48 - hora)
    glBegin(GL_TRIANGLE_FAN)
    glVertex2f(245 - (hora * 100), 706 - (hora * 100))
    for i in range(33):
        a = 2 * math.pi * i / 32
        glVertex2f(245 + 49 * math.cos(a) - (hora * 100), 706 + 49 * math.sin(a) - (hora * 100))
    glEnd()

    # Siluetas edificios
    skyline = [24, 50, 36, 74, 42, 58, 28, 90, 38, 48, 62, 36, 82, 46,
               60, 33, 77, 45, 60, 92, 50, 39, 62, 88, 37, 53, 69, 43]
    glColor3f(.30 - hora, .25 * -hora, .30 - hora)
    glBegin(GL_QUADS)
    for i, h in enumerate(skyline):
        x = i * 54 - 20
        y = 565
        glVertex2f(x, y)
        glVertex2f(x + 47, y)
        glVertex2f(x + 47, y + h)
        glVertex2f(x, y + h)
    glEnd()

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)
    glEnable(GL_LIGHTING)
    glEnable(GL_DEPTH_TEST)


def axes():
    glDisable(GL_LIGHTING)
    glBegin(GL_LINES)
    glColor3f(1, 0, 0)
    glVertex3f(-130, 0, 0)
    glVertex3f(130, 0, 0)
    glColor3f(0, 1, 0)
    glVertex3f(0, 0, 0)
    glVertex3f(0, 100, 0)
    glColor3f(0, 0, 1)
    glVertex3f(0, 0, -130)
    glVertex3f(0, 0, 130)
    glEnd()
    glEnable(GL_LIGHTING)


def draw_cube_light(x, y, z, size, color):
    glColor3fv(color)
    s = size / 2.0
    glBegin(GL_QUADS)
    # Cara superior
    glVertex3f(x - s, y + s, z - s)
    glVertex3f(x + s, y + s, z - s)
    glVertex3f(x + s, y + s, z + s)
    glVertex3f(x - s, y + s, z + s)
    # Frente y atras
    glVertex3f(x - s, y - s, z + s)
    glVertex3f(x + s, y - s, z + s)
    glVertex3f(x + s, y + s, z + s)
    glVertex3f(x - s, y + s, z + s)
    glVertex3f(x - s, y - s, z - s)
    glVertex3f(x + s, y - s, z - s)
    glVertex3f(x + s, y + s, z - s)
    glVertex3f(x - s, y + s, z - s)
    # Izquierda y derecha
    glVertex3f(x - s, y - s, z - s)
    glVertex3f(x - s, y - s, z + s)
    glVertex3f(x - s, y + s, z + s)
    glVertex3f(x - s, y + s, z - s)
    glVertex3f(x + s, y - s, z - s)
    glVertex3f(x + s, y - s, z + s)
    glVertex3f(x + s, y + s, z + s)
    glVertex3f(x + s, y + s, z - s)
    glEnd()


def draw_traffic_indicators(semaforos):
    # Dibuja indicadores visuales de luz verde/roja por eje en cada interseccion
    glDisable(GL_LIGHTING)
    for sem in semaforos:
        sx, _, sz = sem.pos
        if sem.estado_luces == "X_VERDE":
            color_x = (0.1, 0.95, 0.2)
            color_z = (0.95, 0.15, 0.15)
        else:
            color_x = (0.95, 0.15, 0.15)
            color_z = (0.1, 0.95, 0.2)

        # Indicadores sobre los bordes del cruce para Eje X y Eje Z
        draw_cube_light(sx - 10.0, 9.5, sz, 2.2, color_x)
        draw_cube_light(sx + 10.0, 9.5, sz, 2.2, color_x)
        draw_cube_light(sx, 9.5, sz - 10.0, 2.2, color_z)
        draw_cube_light(sx, 9.5, sz + 10.0, 2.2, color_z)
    glEnable(GL_LIGHTING)


def init():
    pygame.init()
    pygame.display.set_mode((WIDTH, HEIGHT), DOUBLEBUF | OPENGL)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(fovy, aspect, znear, zfar)
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_NORMALIZE)
    glEnable(GL_COLOR_MATERIAL)
    glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
    glShadeModel(GL_SMOOTH)
    glEnable(GL_LIGHTING)
    glEnable(GL_LIGHT0)
    glLightfv(GL_LIGHT0, GL_POSITION, (-120, 210, 150, 0))
    glLightfv(GL_LIGHT0, GL_AMBIENT, (.68, .60, .56, 1))
    glLightfv(GL_LIGHT0, GL_DIFFUSE, (.76, .68, .58, 1))
    glClearColor(.51, .41, .46, 1)


def main():
    global camera_angle, camera_radius, camera_height, show_axes, hora

    init()
    city = City()
    city.load()

    # Componentes 3D compartidos para todos los agentes vehiculo
    components = [
        OBJ('MafiaCar/Casing.obj', swapyz=False),
        OBJ('MafiaCar/Wheel.obj', swapyz=False),
        OBJ('MafiaCar/Back_Wheels.obj', swapyz=False)
    ]

    # Inicializar el modelo multiagente de AgentPy
    parametros = {
        'steps': 5000,
        'seed': 42,
        'modo_control': 'shapley',
        'rango_deteccion': 6,
        'max_autos_calle': 4,
        'tasa_x': 0.35,
        'tasa_z': 0.15
    }
    
    modelo = ModeloCiudad(parametros)
    modelo.setup()

    # Diccionario para mapear cada AgenteVehiculo.id con su objeto Carro 3D
    carros_3d = {}

    # Temporizador para sincronizar pasos discretos (AgentPy) con 60 FPS (OpenGL)
    tiempo_acumulado = 0.0
    duracion_step = 0.25  # Cada 0.25s avanza 1 step logico de AgentPy
    paso_actual = 0

    clock = pygame.time.Clock()
    running = True
    while running:
        dt = min(clock.tick(60) / 1000.0, .05)
        hora = ((hora + (1 / 240) * dt) % 1)
        tiempo_acumulado += dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_p:
                    show_axes = not show_axes
                elif event.key == pygame.K_m:
                    # Alternar en vivo entre Shapley y Ciclo Fijo
                    if modelo.p.modo_control == 'shapley':
                        modelo.p.modo_control = 'fijo'
                    else:
                        modelo.p.modo_control = 'shapley'
            elif event.type == pygame.MOUSEWHEEL:
                camera_radius = max(140, min(490, camera_radius - event.y * 18))

        keys = pygame.key.get_pressed()
        if keys[K_LEFT]:
            camera_angle -= 65 * dt
        if keys[K_RIGHT]:
            camera_angle += 65 * dt
        if keys[K_UP]:
            camera_height = min(360, camera_height + 90 * dt)
        if keys[K_DOWN]:
            camera_height = max(65, camera_height - 90 * dt)

        # Ejecutar un step logico de AgentPy cuando se cumple duracion_step
        if tiempo_acumulado >= duracion_step:
            tiempo_acumulado -= duracion_step
            modelo.step()
            paso_actual += 1

            # Registrar nuevos coches creados y limpiar los que ya llegaron a pos_f
            ids_activos = set()
            for v in modelo.vehiculos:
                ids_activos.add(v.id)
                if v.id not in carros_3d:
                    nuevo_carro = Carro(123, 32.0, 3.5)
                    nuevo_carro.getComponents(components)
                    nuevo_carro.Position = list(v.pos)
                    carros_3d[v.id] = nuevo_carro

            ids_borrar = [vid for vid in carros_3d if vid not in ids_activos]
            for vid in ids_borrar:
                del carros_3d[vid]

        # Factor de interpolacion suave entre pasos (0.0 a 1.0)
        alpha = min(1.0, tiempo_acumulado / duracion_step)

        # Actualizar posicion e interpolacion 3D de cada vehiculo activo
        en_mov = 0
        for v in modelo.vehiculos:
            if v.moviendose:
                en_mov += 1
            if v.id in carros_3d:
                carros_3d[v.id].update_agente(
                    v.pos_anterior,
                    v.pos,
                    v.dir,
                    alpha,
                    v.moviendose,
                    dt
                )

        total_activos = len(modelo.vehiculos)
        fluidez = (en_mov / total_activos * 100.0) if total_activos > 0 else 100.0
        pygame.display.set_caption(
            f"Ciudad Multiagente | Modo: {modelo.p.modo_control.upper()} (Tecla M) | "
            f"Step: {paso_actual} | Activos: {total_activos} | Fluidez: {fluidez:.1f}% | Completados: {modelo.completados}"
        )

        # Renderizado OpenGL
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        background()
        camera()
        city.draw()
        draw_traffic_indicators(modelo.semaforos)

        for car in carros_3d.values():
            car.draw()

        if show_axes:
            axes()

        pygame.display.flip()

    pygame.quit()


if __name__ == '__main__':
    main()