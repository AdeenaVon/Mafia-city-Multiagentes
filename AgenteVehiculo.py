import agentpy as ap
import numpy as np
import pandas as pd


class AgenteVehiculo(ap.Agent):

    def setup(self):
        # self. de ubicacion en coordenadas, todos estan en formato [x, y, z]
        self.pos = [0.0, 0.0, 0.0]
        self.pos_anterior = [0.0, 0.0, 0.0]
        self.pos_i = [0.0, 0.0, 0.0]
        self.pos_f = [0.0, 0.0, 0.0]
        self.dir = [0.0, 0.0, 0.0]  # [8,0,0] derecha, [-8,0,0] izquierda, [0,0,8] abajo, [0,0,-8] arriba

        # comunicacion con semaforo
        self.buzon = []
        self.eta = 999
        self.permiso_avanzar = True

        # movimiento
        self.moviendose = False
        self.objetivo = False

        # para shapley (0 = horizontal eje X, 1 = vertical eje Z)
        self.coalicion = 0

    def calcular_eta(self, pos_semaforo):
        # Distancia en pasos de 8 unidades hasta el semaforo
        dx = abs(pos_semaforo[0] - self.pos[0]) / 8.0
        dz = abs(pos_semaforo[2] - self.pos[2]) / 8.0
        self.eta = int(round(dx + dz))

    def enviar_request(self, semaforo):
        mensaje = {
            'performative': 'REQUEST',
            'ontology': 'solicitud_paso',
            'sender': self.id,
            'eta': self.eta,
            'coalicion': self.coalicion,
            'moviendose': self.moviendose
        }
        semaforo.buzon.append(mensaje)

    def procesar_buzon(self):
        for mensaje in self.buzon:
            if mensaje['performative'] == 'INFORM':
                self.permiso_avanzar = mensaje['permiso_avanzar']

        self.buzon = []

    def moverse(self):
        # Guardar posicion anterior para que el motor 3D interpole suave
        self.pos_anterior = list(self.pos)

        siguiente_pos = [
            self.pos[0] + self.dir[0],
            self.pos[1] + self.dir[1],
            self.pos[2] + self.dir[2]
        ]

        # Si esta justo frente al cruce (eta == 1) y no tiene luz verde, se detiene
        if self.eta == 1 and self.permiso_avanzar == False:
            self.moviendose = False
            return

        # Si la celda de enfrente esta libre, avanza 8 unidades
        if self.model.celda_ocupada(siguiente_pos, self.id) == False:
            self.pos = siguiente_pos
            self.moviendose = True
        else:
            self.moviendose = False

    def verificar_objetivo(self):
        if self.pos == self.pos_f:
            self.objetivo = True
            self.moviendose = False

    def step(self):
        if self.objetivo == True:
            return

        self.procesar_buzon()
        self.moverse()
        self.verificar_objetivo()