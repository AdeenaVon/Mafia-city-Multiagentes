from OpenGL.GL import *
from objloader import OBJ


class City:
    def __init__(self):
        self.roads = [-72.0, 0.0, 72.0]
        self.width = 16.0
        self.assets = {}
        self.list = 0
        self.tl_box = (-0.5, 0.5, 0.0, 8.0, -0.5, 0.5)

    def load(self):
        names = ["building_shop", "building_tall", "building_corner",
                 "building_bank", "building_house", "planter_tree",
                 "streetlamp", "traffic_light", "bench", "fountain",
                 "hedge"]
        for name in names:
            self.assets[name] = OBJ("CityAssets/" + name + ".obj", swapyz=False)

        # Calcular limites del modelo traffic_light.obj para ubicar sus focos rojo y verde exactos
        verts = self.assets["traffic_light"].vertices
        if verts:
            xs = [v[0] for v in verts]
            ys = [v[1] for v in verts]
            zs = [v[2] for v in verts]
            self.tl_box = (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

        self.list = glGenLists(1)
        glNewList(self.list, GL_COMPILE)
        self.draw_floor()
        self.draw_decorations()
        glEndList()

    def quad(self, x1, z1, x2, z2, y, color):
        glColor3fv(color)
        glBegin(GL_QUADS)
        glVertex3f(x1, y, z1)
        glVertex3f(x2, y, z1)
        glVertex3f(x2, y, z2)
        glVertex3f(x1, y, z2)
        glEnd()

    def draw_arrow(self, x, z, rot=0):
        glPushMatrix()
        glTranslatef(x, .055, z)
        glRotatef(rot, 0, 1, 0)
        glColor3f(1.0, .85, .35)

        # Cuerpo rectangular: 4 x 20 unidades
        glBegin(GL_QUADS)
        glVertex3f(-2, 0, -14)
        glVertex3f(-2, 0, 6)
        glVertex3f(2, 0, 6)
        glVertex3f(2, 0, -14)
        glEnd()

        # Punta triangular: 8 unidades de ancho y 8 de largo
        glBegin(GL_TRIANGLES)
        glVertex3f(-4, 0, 6)
        glVertex3f(0, 0, 14)
        glVertex3f(4, 0, 6)
        glEnd()

        glPopMatrix()

    def draw_arrows(self):
        # Una flecha por tramo, fuera de los cruces
        tramos = [-106, -36, 36, 106]

        for r in self.roads:
            # Calles horizontales (eje X)
            rot_x = -90 if r == 0 else 90
            for x in tramos:
                self.draw_arrow(x, r - 3, rot_x)

            # Calles verticales (eje Z)
            rot_z = 180 if r == 0 else 0
            for z in tramos:
                self.draw_arrow(r - 3, z, rot_z)

    def draw_floor(self):
        glDisable(GL_TEXTURE_2D)
        glDisable(GL_LIGHTING)
        # Terreno oscuro, asfalto bajo y aceras ligeramente elevadas
        self.quad(-130, -130, 130, 130, -.10, (.35, .32, .31))
        for r in self.roads:
            self.quad(r-8, -128, r+8, 128, .02, (.135, .145, .17))  # horizontal
            self.quad(-128, r-8, 128, r+8, .02, (.135, .145, .17))  # vertical
        blocks = [(-128, -80), (-64, -8), (8, 64), (80, 128)]
        for x1, x2 in blocks:
            for z1, z2 in blocks:
                self.quad(x1, z1, x2, z2, .24, (.61, .56, .53))

        # cuadriculado ligero de las banquetas, fuera del asfalto
        glLineWidth(1.0)
        glColor3f(.66, .61, .59)
        glBegin(GL_LINES)
        for x in range(-128, 129, 8):
            for z in range(-128, 129, 8):
                if self.on_road(x, z, 9.0):
                    continue
                glVertex3f(x, .246, z-4)
                glVertex3f(x, .246, z+4)
                glVertex3f(x-4, .246, z)
                glVertex3f(x+4, .246, z)
        glEnd()

        # Los pasos peatonales rodean los 9 cruces, sin cerrar el centro
        for x in self.roads:
            for z in self.roads:
                for i in range(-3, 4):
                    off = i*1.8
                    self.quad(x+off-.45, z-12, x+off+.45, z-9, .040, (.94, .92, .85))
                    self.quad(x+off-.45, z+9, x+off+.45, z+12, .040, (.94, .92, .85))
                    self.quad(x-12, z+off-.45, x-9, z+off+.45, .040, (.94, .92, .85))
                    self.quad(x+9, z+off-.45, x+12, z+off+.45, .040, (.94, .92, .85))

        # bordes finos para distinguir acera de calle
        for r in self.roads:
            for a, b in [(-128, -81), (-63, -9), (9, 63), (81, 128)]:
                self.quad(r-8.8, a, r-8.05, b, .247, (.77, .72, .67))
                self.quad(r+8.05, a, r+8.8, b, .247, (.77, .72, .67))
                self.quad(a, r-8.8, b, r-8.05, .15, (.77, .72, .67))
                self.quad(a, r+8.05, b, r+8.8, .15, (.77, .72, .67))

        # La plaza ocupa la manzana (-36,-36), NO el cruce (0,0)
        self.quad(-59, -59, -13, -13, .253, (.66, .61, .55))
        for x in range(-59, -12, 5):
            glColor3f(.72, .67, .60)
            glBegin(GL_LINES)
            glVertex3f(x, .260, -59)
            glVertex3f(x, .260, -13)
            glEnd()
        for z in range(-59, -12, 5):
            glColor3f(.72, .67, .60)
            glBegin(GL_LINES)
            glVertex3f(-59, .260, z)
            glVertex3f(-13, .260, z)
            glEnd()
        # Flechas de sentido de circulacion sobre el asfalto
        self.draw_arrows()
        glEnable(GL_LIGHTING)

    def put(self, name, x, z, rot=0, scale=1.0, y=.25):
        glPushMatrix()
        glTranslatef(x, y, z)
        glRotatef(rot, 0, 1, 0)
        glScalef(scale, scale, scale)
        self.assets[name].render()
        glPopMatrix()

    def draw_decorations(self):
        # Cada edificio está centrado en una manzana, nunca sobre una calle
        buildings = [
            (-104, -104, "building_house", 0), (-36, -104, "building_shop", 0),
            (36, -104, "building_tall", 0), (104, -104, "building_house", 0),
            (-104, -36, "building_corner", 90), (36, -36, "building_bank", 180),
            (104, -36, "building_tall", 0),
            (-104, 36, "building_shop", 0), (-36, 36, "building_corner", 180),
            (36, 36, "building_shop", -90), (104, 36, "building_house", 0),
            (-104, 104, "building_house", 0), (-36, 104, "building_tall", 180),
            (36, 104, "building_corner", 180), (104, 104, "building_house", 0),
        ]
        for x, z, name, rot in buildings:
            self.put(name, x, z, rot)

        # Plaza y fuente, entre las calles x=-72/0 y z=-72/0
        self.put('fountain', -36, -36)
        self.put('bench', -53, -36, 90, .85)
        self.put('bench', -19, -36, -90, .85)
        for x, z in [(-51, -51), (-21, -51), (-51, -21), (-21, -21)]:
            self.put('planter_tree', x, z, 0, .88)
        for x, z in [(-36, -54), (-36, -18)]:
            self.put('hedge', x, z)

        # Árboles y jardineras cerca de las fachadas
        extra_trees = [(-118, -83), (-83, -118), (-16, -104), (87, -104),
                       (118, -84), (-117, -16), (116, -14),
                       (-117, 52), (117, 50), (-105, 87), (105, 89), (-18, 115), (17, 115)]
        for x, z in extra_trees:
            self.put('planter_tree', x, z, 0, .82)
        for x, z, rot in [(-104, -55, 0), (104, -55, 0), (-104, 55, 0), (104, 55, 0)]:
            self.put('hedge', x, z, rot)

        # Farolas repartidas junto a las esquinas de las manzanas
        lamp_positions = [
            (-116, -116), (-85, -116), (-55, -116), (-15, -116), (16, -116), (55, -116), (86, -116), (116, -116),
            (-116, -55), (-116, -15), (-116, 16), (-116, 55), (-116, 86), (-116, 116),
            (116, -55), (116, -15), (116, 16), (116, 55), (116, 86), (116, 116),
            (-85, 116), (-55, 116), (-15, 116), (16, 116), (55, 116), (86, 116),
            (-57, -57), (-15, -57), (-57, -15), (-15, -15),
            (15, -57), (57, -57), (15, 15), (57, 15)
        ]
        for x, z in lamp_positions:
            self.put('streetlamp', x, z, 0, .95)

    def _draw_single_traffic_light(self, x, z, rot, en_verde, scale=0.95):
        # Dibuja el poste 3D traffic_light.obj y enciende su foco rojo o verde en la cabeza
        glPushMatrix()
        glTranslatef(x, 0.25, z)
        glRotatef(rot, 0, 1, 0)
        glScalef(scale, scale, scale)

        self.assets["traffic_light"].render()

        min_x, max_x, min_y, max_y, min_z, max_z = self.tl_box
        cx = (min_x + max_x) * 0.5
        cz = (min_z + max_z) * 0.5
        altura = max_y - min_y
        ancho = max(0.32, (max_x - min_x) * 0.32)
        prof = (max_z - min_z) * 0.5 + 0.08

        # Alturas relativas de los dos focos en la cabeza del semaforo
        y_rojo_1 = min_y + altura * 0.84
        y_rojo_2 = min_y + altura * 0.92
        y_verde_1 = min_y + altura * 0.72
        y_verde_2 = min_y + altura * 0.80

        if en_verde:
            color_rojo = (0.18, 0.02, 0.02)
            emision_rojo = (0.0, 0.0, 0.0, 1.0)
            color_verde = (0.1, 1.0, 0.2)
            emision_verde = (0.1, 0.95, 0.2, 1.0)
        else:
            color_rojo = (1.0, 0.1, 0.1)
            emision_rojo = (0.95, 0.1, 0.1, 1.0)
            color_verde = (0.02, 0.18, 0.02)
            emision_verde = (0.0, 0.0, 0.0, 1.0)

        glDisable(GL_TEXTURE_2D)

        # Foco superior (ROJO) visible por ambos lados de la cabeza del semaforo
        glColor3fv(color_rojo)
        glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, emision_rojo)
        glBegin(GL_QUADS)
        glVertex3f(cx - ancho, y_rojo_1, cz + prof)
        glVertex3f(cx + ancho, y_rojo_1, cz + prof)
        glVertex3f(cx + ancho, y_rojo_2, cz + prof)
        glVertex3f(cx - ancho, y_rojo_2, cz + prof)

        glVertex3f(cx - ancho, y_rojo_1, cz - prof)
        glVertex3f(cx + ancho, y_rojo_1, cz - prof)
        glVertex3f(cx + ancho, y_rojo_2, cz - prof)
        glVertex3f(cx - ancho, y_rojo_2, cz - prof)
        glEnd()

        # Foco inferior (VERDE) visible por ambos lados de la cabeza del semaforo
        glColor3fv(color_verde)
        glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, emision_verde)
        glBegin(GL_QUADS)
        glVertex3f(cx - ancho, y_verde_1, cz + prof)
        glVertex3f(cx + ancho, y_verde_1, cz + prof)
        glVertex3f(cx + ancho, y_verde_2, cz + prof)
        glVertex3f(cx - ancho, y_verde_2, cz + prof)

        glVertex3f(cx - ancho, y_verde_1, cz - prof)
        glVertex3f(cx + ancho, y_verde_1, cz - prof)
        glVertex3f(cx + ancho, y_verde_2, cz - prof)
        glVertex3f(cx - ancho, y_verde_2, cz - prof)
        glEnd()

        glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, (0.0, 0.0, 0.0, 1.0))
        glPopMatrix()

    def draw_semaforos(self, semaforos):
        # Dibuja los 2 semaforos fisicos en cada cruce, orientados hacia el trafico de cada calle
        for sem in semaforos:
            sx, _, sz = sem.pos
            x_verde = (sem.estado_luces == "X_VERDE")
            z_verde = (sem.estado_luces == "Z_VERDE")

            # Semaforo del Eje X (colocado en la acera derecha segun el sentido de la calle X)
            if sz == 0.0:
                self._draw_single_traffic_light(sx + 11.0, sz - 11.0, 90, x_verde)
            else:
                self._draw_single_traffic_light(sx - 11.0, sz + 11.0, -90, x_verde)

            # Semaforo del Eje Z (colocado en la acera derecha segun el sentido de la calle Z)
            if sx == 0.0:
                self._draw_single_traffic_light(sx + 11.0, sz + 11.0, 0, z_verde)
            else:
                self._draw_single_traffic_light(sx - 11.0, sz - 11.0, 180, z_verde)

    def draw(self):
        glCallList(self.list)

    def on_road(self, x, z, margin=6.3):
        if abs(x) > 123 or abs(z) > 123:
            return False
        return (min(abs(x-r) for r in self.roads) < margin or
                min(abs(z-r) for r in self.roads) < margin)