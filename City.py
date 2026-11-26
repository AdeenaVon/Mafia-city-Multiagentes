from OpenGL.GL import *
from objloader import OBJ


class City:
    def __init__(self):
        self.roads = [-72.0, 0.0, 72.0]
        self.width = 16.0
        self.assets = {}
        self.list = 0

    def load(self):
        names = ["building_shop", "building_tall", "building_corner",
                 "building_bank", "building_house", "planter_tree",
                 "streetlamp", "traffic_light", "bench", "fountain",
                 "hedge"]
        for name in names:
            self.assets[name] = OBJ("CityAssets/" + name + ".obj", swapyz=False)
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

    def draw_floor(self):
        glDisable(GL_TEXTURE_2D)
        glDisable(GL_LIGHTING)
        # Terreno oscuro, asfalto bajo y aceras ligeramente elevadas
        self.quad(-130, -130, 130, 130, -.10, (.35, .32, .31))
        for r in self.roads:
            self.quad(r-8, -128, r+8, 128, .02, (.135, .145, .17)) #horizontal
            self.quad(-128, r-8, 128, r+8, .02, (.135, .145, .17)) #vertical
        blocks = [(-128,-80), (-64,-8), (8,64), (80,128)]
        for x1,x2 in blocks:
            for z1,z2 in blocks:
                self.quad(x1,z1,x2,z2,.24,(.61,.56,.53))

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

        # franjas de separación únicamente entre intersecciones
        #for road in self.roads:
            #for start, end in [(-128, -84), (-60, -12), (12, 60), (84, 128)]:
                #n = start + 3
                #while n + 5 < end:
                    #self.quad(road-.28, n, road+.28, n+5, .037, (.91,.88,.72))
                    #self.quad(n, road-.28, n+5, road+.28, .037, (.91,.88,.72))
                    #n += 10

        # Los pasos peatonales rodean los 9 cruces, sin cerrar el centro
        for x in self.roads:
            for z in self.roads:
                for i in range(-3,4):
                    off = i*1.8
                    self.quad(x+off-.45, z-12, x+off+.45, z-9, .040, (.94,.92,.85))
                    self.quad(x+off-.45, z+9, x+off+.45, z+12, .040, (.94,.92,.85))
                    self.quad(x-12, z+off-.45, x-9, z+off+.45, .040, (.94,.92,.85))
                    self.quad(x+9, z+off-.45, x+12, z+off+.45, .040, (.94,.92,.85))

        # bordes finos para distinguir acera de calle
        for r in self.roads:
            for a,b in [(-128,-81),(-63,-9),(9,63),(81,128)]:
                self.quad(r-8.8,a,r-8.05,b,.247,(.77,.72,.67))
                self.quad(r+8.05,a,r+8.8,b,.247,(.77,.72,.67))
                self.quad(a,r-8.8,b,r-8.05,.15,(.77,.72,.67))
                self.quad(a,r+8.05,b,r+8.8,.15,(.77,.72,.67))

        # La plaza ocupa la manzana (-36,-36), NO el cruce (0,0)
        self.quad(-59, -59, -13, -13, .253, (.66,.61,.55))
        for x in range(-59,-12,5):
            glColor3f(.72,.67,.60)
            glBegin(GL_LINES)
            glVertex3f(x,.260,-59)
            glVertex3f(x,.260,-13)
            glEnd()
        for z in range(-59,-12,5):
            glColor3f(.72,.67,.60)
            glBegin(GL_LINES)
            glVertex3f(-59,.260,z)
            glVertex3f(-13,.260,z)
            glEnd()
        glEnable(GL_LIGHTING)
    
    def draw_arrow(self):
        glDisable(GL_TEXTURE_2D)
        glDisable(GL_LIGHTING)
        self.quad((.99,.99,.0))
        glBegin(GL_TRIANGLES)
        glVertex3f()
        glVertex3f()
        glVertex3f()
        glEnd()
        

    def put(self, name, x, z, rot=0, scale=1.0, y=.25):
        glPushMatrix()
        glTranslatef(x, y, z)
        glRotatef(rot, 0, 1, 0)
        glScalef(scale, scale, scale)
        self.assets[name].render()
        glPopMatrix()

    def draw_decorations(self):
        # Cada edificio está centrado en una manzana, nunca sobre una calle :0
        buildings = [
            (-104,-104,"building_house",  0), (-36,-104,"building_shop", 0),
            (36,-104,"building_tall", 0), (104,-104,"building_house", 0),
            (-104,-36,"building_corner", 90), (36,-36,"building_bank", 180),
            (104,-36,"building_tall", 0),
            (-104,36,"building_shop", 0), (-36,36,"building_corner", 180),
            (36,36,"building_shop", -90), (104,36,"building_house", 0),
            (-104,104,"building_house", 0), (-36,104,"building_tall", 180),
            (36,104,"building_corner", 180), (104,104,"building_house", 0),
        ]
        for x,z,name,rot in buildings:
            self.put(name,x,z,rot)

        # Plaza y fuente, entre las calles x=-72/0 y z=-72/0
        self.put('fountain', -36, -36)
        self.put('bench', -53, -36, 90, .85)
        self.put('bench', -19, -36, -90, .85)
        for x,z in [(-51,-51),(-21,-51),(-51,-21),(-21,-21)]:
            self.put('planter_tree', x, z, 0, .88)
        for x,z in [(-36,-54),(-36,-18)]:
            self.put('hedge', x,z)

        # Árboles y jardineras cerca de las fachadas
        extra_trees = [(-118,-83),(-83,-118),(-16,-104), (87,-104),
                       (118,-84),(-117,-16),(116,-14),
                       (-117,52),(117,50),(-105,87),(105,89),(-18,115),(17,115)]
        for x,z in extra_trees:
            self.put('planter_tree',x,z,0,.82)
        for x,z,rot in [(-104,-55,0),(104,-55,0),(-104,55,0),(104,55,0)]:
            self.put('hedge',x,z,rot)

        # Señales de tráfico sobre la acera, orientadas hacia el asfalto
        for x in self.roads:
            for z in self.roads:
                self.put('traffic_light',x+11,z+11,180,.93)

        # Farolas repartidas junto a las esquinas de las manzanas
        lamp_positions=[
            (-116,-116),(-85,-116),(-55,-116),(-15,-116),(16,-116),(55,-116),(86,-116),(116,-116),
            (-116,-55),(-116,-15),(-116,16),(-116,55),(-116,86),(-116,116),
            (116,-55),(116,-15),(116,16),(116,55),(116,86),(116,116),
            (-85,116),(-55,116),(-15,116),(16,116),(55,116),(86,116),
            (-57,-57),(-15,-57),(-57,-15),(-15,-15),
            (15,-57),(57,-57),(15,15),(57,15)
        ]
        for x,z in lamp_positions:
            self.put('streetlamp', x,z,0,.95)

    def draw(self):
        glCallList(self.list)

    def on_road(self, x, z, margin=6.3):
        if abs(x) > 123 or abs(z) > 123:
            return False
        return (min(abs(x-r) for r in self.roads) < margin or
                min(abs(z-r) for r in self.roads) < margin)
