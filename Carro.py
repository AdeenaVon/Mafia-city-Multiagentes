import math
from OpenGL.GL import *


class Carro:
    SEMIVIA_DELANTERA = 0.73
    EJE_DELANTERO_Z = 1.301
    EJE_TRASERO_Z = -1.309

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
        self.giro = None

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
        
    
    def update_agente(self, pos_anterior, pos_actual, dir_vec, alpha, moviendose):
        x_anterior, _, z_anterior = pos_anterior
        x_actual, _, z_actual = pos_actual
        paso_x = x_actual - x_anterior
        paso_z = z_actual - z_anterior
        dir_x, _, dir_z = dir_vec

        # Al llegar a un cruce, el agente ya apunta hacia el siguiente tramo.
        if moviendose and paso_z * dir_x - paso_x * dir_z != 0:
            self.giro = ((x_actual, z_actual), (paso_x, paso_z), (dir_x, dir_z))

        self.Ll_F_Ry = 0.0
        if self.giro is not None:
            cruce, entrada, salida = self.giro
            if (x_actual, z_actual) == cruce:
                # Si el agente se detiene en el cruce, conservar la mitad de la curva.
                progreso = alpha / 2 if moviendose else 0.5
            elif (x_anterior, z_anterior) == cruce:
                progreso = (1 + alpha) / 2
            else:
                self.giro = None

        if self.giro is None:
            x = x_anterior + paso_x * alpha
            z = z_anterior + paso_z * alpha
        else:
            # Bézier cuadrática con el centro del cruce como punto de control.
            # Las tangentes de los extremos coinciden con las calles.
            cx, cz = cruce
            entrada_x, entrada_z = entrada
            salida_x, salida_z = salida
            restante = 1 - progreso
            x = cx - restante**2 * entrada_x + progreso**2 * salida_x
            z = cz - restante**2 * entrada_z + progreso**2 * salida_z
            dir_x = restante * entrada_x + progreso * salida_x
            dir_z = restante * entrada_z + progreso * salida_z

            sentido = math.copysign(1.0, entrada_z * salida_x - entrada_x * salida_z)
            self.Ll_F_Ry = sentido * 38.0 * math.sin(math.pi * progreso)

        self.Body_Ry = math.degrees(math.atan2(dir_x, dir_z))
        distancia = math.hypot(x - self.Position[0], z - self.Position[2])
        self.Position[0] = x
        self.Position[2] = z
        self.Llanta_ang += math.degrees(distancia / (0.373 * self.Scale))

    def front_wheel(self, x, mirror=False):
        # Ackermann: la rueda interior apunta más hacia el centro del giro.
        distancia_ejes = self.EJE_DELANTERO_Z - self.EJE_TRASERO_Z
        tangente = math.tan(math.radians(self.Ll_F_Ry))
        angulo = math.degrees(math.atan2(
            distancia_ejes * tangente,
            distancia_ejes - x * tangente,
        ))

        glPushMatrix()
        glTranslatef(x, -0.509, self.EJE_DELANTERO_Z)
        glRotatef(angulo, 0, 1, 0)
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
        self.front_wheel(self.SEMIVIA_DELANTERA)
        self.front_wheel(-self.SEMIVIA_DELANTERA, mirror=True)
        glPushMatrix()
        glTranslatef(0, -0.509, self.EJE_TRASERO_Z)
        glRotatef(self.Llanta_ang, 1, 0, 0)
        self.component[2].render()           # ruedas traseras completas
        glPopMatrix()
        glPopMatrix()
