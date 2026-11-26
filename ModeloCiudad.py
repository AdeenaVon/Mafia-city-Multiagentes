import agentpy as ap
import numpy as np
import pandas as pd

from AgenteVehiculo import AgenteVehiculo
from AgenteSemaforo import AgenteSemaforo


class ModeloCiudad(ap.Model):

    def setup(self):
        # Calles reales de City.py (-128 a 128, carreteras en -72, 0, 72)
        # Cada paso avanza 8.0 unidades
        self.rutas = [
            {'pos_i': [-128.0, 0.0, -72.0], 'pos_f': [128.0, 0.0, -72.0], 'dir': [8.0, 0.0, 0.0],  'coalicion': 0},
            {'pos_i': [128.0, 0.0, 0.0],    'pos_f': [-128.0, 0.0, 0.0],  'dir': [-8.0, 0.0, 0.0], 'coalicion': 0},
            {'pos_i': [-128.0, 0.0, 72.0],  'pos_f': [128.0, 0.0, 72.0],  'dir': [8.0, 0.0, 0.0],  'coalicion': 0},
            {'pos_i': [-72.0, 0.0, -128.0], 'pos_f': [-72.0, 0.0, 128.0], 'dir': [0.0, 0.0, 8.0],  'coalicion': 1},
            {'pos_i': [0.0, 0.0, 128.0],    'pos_f': [0.0, 0.0, -128.0],  'dir': [0.0, 0.0, -8.0], 'coalicion': 1},
            {'pos_i': [72.0, 0.0, -128.0],  'pos_f': [72.0, 0.0, 128.0],  'dir': [0.0, 0.0, 8.0],  'coalicion': 1}
        ]

        # 9 semaforos independientes en los cruces (-72, 0, 72)
        cruces = [
            [-72.0, 0.0, -72.0], [0.0, 0.0, -72.0], [72.0, 0.0, -72.0],
            [-72.0, 0.0, 0.0],   [0.0, 0.0, 0.0],   [72.0, 0.0, 0.0],
            [-72.0, 0.0, 72.0],  [0.0, 0.0, 72.0],  [72.0, 0.0, 72.0]
        ]

        self.semaforos = ap.AgentList(self, len(cruces), AgenteSemaforo)
        for i in range(len(cruces)):
            self.semaforos[i].pos = list(cruces[i])

        self.vehiculos = ap.AgentList(self, 0, AgenteVehiculo)
        self.completados = 0

    def generar_vehiculos(self):
        for ruta in self.rutas:
            prob = self.p.tasa_z
            if ruta['coalicion'] == 0:
                prob = self.p.tasa_x

            if self.random.random() < prob:
                if self.celda_ocupada(ruta['pos_i'], -1) == False:
                    coche = AgenteVehiculo(self)
                    coche.pos_i = list(ruta['pos_i'])
                    coche.pos = list(ruta['pos_i'])
                    coche.pos_anterior = list(ruta['pos_i'])
                    coche.pos_f = list(ruta['pos_f'])
                    coche.dir = list(ruta['dir'])
                    coche.coalicion = ruta['coalicion']
                    self.vehiculos.append(coche)

    def celda_ocupada(self, posicion, ignorar_id):
        for v in self.vehiculos:
            if v.objetivo == False and v.id != ignorar_id:
                if v.pos == posicion:
                    return True
        return False

    def obtener_semaforo_adelante(self, vehiculo):
        mejor_sem = None
        menor_dist = 999

        vx = vehiculo.pos[0]
        vz = vehiculo.pos[2]
        dx = vehiculo.dir[0]
        dz = vehiculo.dir[2]

        for sem in self.semaforos:
            sx = sem.pos[0]
            sz = sem.pos[2]

            if dx != 0 and vz == sz:
                # Pasos de 8 unidades hacia adelante
                signo = 1.0 if dx > 0 else -1.0
                dist = ((sx - vx) * signo) / 8.0
                if dist >= 1 and dist < menor_dist:
                    menor_dist = dist
                    mejor_sem = sem

            if dz != 0 and vx == sx:
                signo = 1.0 if dz > 0 else -1.0
                dist = ((sz - vz) * signo) / 8.0
                if dist >= 1 and dist < menor_dist:
                    menor_dist = dist
                    mejor_sem = sem

        return mejor_sem

    def buscar_vehiculo(self, id_buscado):
        for v in self.vehiculos:
            if v.id == id_buscado:
                return v
        return None

    def step(self):
        # 1. Nacen nuevos coches
        self.generar_vehiculos()

        # 2. Los coches buscan su semaforo y le mandan REQUEST si estan cerca
        for v in self.vehiculos:
            if v.objetivo == False:
                sem = self.obtener_semaforo_adelante(v)
                if sem != None:
                    v.calcular_eta(sem.pos)
                    if v.eta <= self.p.rango_deteccion:
                        v.enviar_request(sem)
                    else:
                        v.permiso_avanzar = True
                else:
                    v.eta = 999
                    v.permiso_avanzar = True

        # 3. Cada semaforo decide con Shapley y responde INFORM
        self.semaforos.step()

        # 4. Los coches leen su buzon y avanzan
        self.vehiculos.step()

        # 5. Contar los que llegaron a pos_f y quitarlos
        activos = []
        for v in self.vehiculos:
            if v.objetivo == True:
                self.completados += 1
            else:
                activos.append(v)

        self.vehiculos = ap.AgentList(self, activos)

        # 6. Guardar metricas del paso
        total = len(self.vehiculos)
        en_movimiento = 0
        for v in self.vehiculos:
            if v.moviendose == True:
                en_movimiento += 1

        fluidez = 100.0
        if total > 0:
            fluidez = (en_movimiento / total) * 100.0

        self.record('Fluidez', fluidez)
        self.record('Vehiculos_Activos', total)