import math
from OpenGL.GL import *


class Carro:
    def __init__(self, dim=123, vel=13.0, scale=3.0):
        self.DimBoard = dim
        self.Position = [0.0, 0.0, 0.0]
        self.Body_Ry = 0.0
        self.vel = vel
        self.Scale = scale
        self.component = []
        self.Avanza = 0
        self.Rota = 0
        self.Ll_F_Ry = 0.0
        self.Llanta_ang = 0.0
        self.motor_cos = 0.0
        self.city = None

    def getComponents(self, comp):
        self.component = comp

    def setAvanza(self, direction=1):
        self.Avanza = direction

    def setRota(self, direction):
        if direction == 'L':
            self.Rota = 1
        elif direction == 'R':
            self.Rota = -1
    
    def motor_animation(self):
        if self.motor_cos > 360.0:
            self.motor_cos = 0.0
        self.motor_cos += 0.2
        m = math.cos(self.motor_cos) * 0.5
        return m
        

    def update(self, dt):
        if self.Rota:
            self.Body_Ry += self.Rota * 82.0 * dt
            self.Ll_F_Ry = self.Rota * 23.0
        else:
            self.Ll_F_Ry = 0.0

        if self.Avanza:
            distance = self.vel * dt * self.Avanza
            angle = math.radians(self.Body_Ry)
            new_x = self.Position[0] + math.sin(angle) * distance
            new_z = self.Position[2] + math.cos(angle) * distance
            # No atravesar edificios ni salir del mapa:
            if self.city is None or self.city.on_road(new_x, new_z):
                self.Position[0] = new_x
                self.Position[2] = new_z
                radius = 0.373 * self.Scale
                self.Llanta_ang += math.degrees(distance / radius)

        self.Avanza = 0
        self.Rota = 0
        
    
    #SE AGREGO ESTEEEEEEE
    def update_agente(self, pos_anterior, pos_actual, dir_vec, alpha, moviendose, dt):
        # Interpolacion lineal (lerp) entre la posicion del paso anterior y el paso actual
        self.Position[0] = pos_anterior[0] + (pos_actual[0] - pos_anterior[0]) * alpha
        self.Position[2] = pos_anterior[2] + (pos_actual[2] - pos_anterior[2]) * alpha

        # Orientacion del modelo 3D segun el vector direccion [dx, dy, dz]
        if dir_vec[0] > 0:
            self.Body_Ry = 90.0
        elif dir_vec[0] < 0:
            self.Body_Ry = -90.0
        elif dir_vec[2] > 0:
            self.Body_Ry = 0.0
        elif dir_vec[2] < 0:
            self.Body_Ry = 180.0

        # Girar llantas unicamente si el agente esta avanzando
        if moviendose:
            radius = 0.373 * self.Scale
            self.Llanta_ang += math.degrees((self.vel * dt) / radius)

    def front_wheel(self, x, mirror=False):
        glPushMatrix()
        glTranslatef(x, -0.509, 1.301)
        glRotatef(self.Ll_F_Ry, 0, 1, 0)
        glRotatef(self.Llanta_ang, 1, 0, 0)
        if mirror:
            glScalef(-1, 1, 1)
        self.component[1].render()
        glPopMatrix()
    
    

    def draw(self):
        glPushMatrix()
        # El modelo original tiene la base de ruedas en Y=-0.882.
        motor = self.motor_animation()
        glTranslatef(self.Position[0], 0.03 + (0.882*self.Scale) + motor, self.Position[2])
        glRotatef(self.Body_Ry, 0, 1, 0)
        glScalef(self.Scale, self.Scale, self.Scale)
        self.component[0].render()           # carroceria, sin ruedas incrustadas
        self.front_wheel(0.73, False)         # izquierda
        self.front_wheel(-0.73, True)         # derecha
        glPushMatrix()
        glTranslatef(0, -0.509, -1.309)
        glRotatef(self.Llanta_ang, 1, 0, 0)
        self.component[2].render()           # ruedas traseras completas
        glPopMatrix()
        glPopMatrix()
