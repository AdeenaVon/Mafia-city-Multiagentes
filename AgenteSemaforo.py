import math
import agentpy as ap
import numpy as np
import pandas as pd
from itertools import combinations


class AgenteSemaforo(ap.Agent):

    def setup(self):
        # self. de ubicacion y estado
        self.pos = [0.0, 0.0, 0.0]
        self.estado_luces = "X_VERDE"  # "X_VERDE" o "Z_VERDE"
        self.contador_fijo = 0

        # comunicacion y cola local
        self.buzon = []
        self.cola = []

        # para shapley
        self.coaliciones = {0: [], 1: []}
        self.valores_shapley = [0.0, 0.0]

    def procesar_buzon(self):
        self.cola = []
        ids_vistos = []

        for mensaje in self.buzon:
            if mensaje['performative'] == 'REQUEST':
                if mensaje['sender'] not in ids_vistos:
                    self.cola.append(mensaje)
                    ids_vistos.append(mensaje['sender'])

        self.buzon = []

    def formar_coaliciones(self):
        self.coaliciones = {0: [], 1: []} #(0 = horizontal eje X, 1 = vertical eje Z)

        for peticion in self.cola:
            grupo = peticion['coalicion']
            self.coaliciones[grupo].append(peticion)

    def funcion_caracteristica(self, subconjunto):
        if len(subconjunto) == 0:
            return 0.0

        valor = 0.0
        for grupo in subconjunto:
            # Cada coche esperando aporta 1
            valor += len(self.coaliciones[grupo])

        # Bono de +1 por prevencion de choques cuando coordina ambas calles
        if len(subconjunto) == 2:
            valor += 1.0

        return valor

    def calcular_shapley(self):
        jugadores = [0, 1]
        n = 2
        self.valores_shapley = [0.0, 0.0]

        for i in jugadores:
            otros = [j for j in jugadores if j != i]
            contribucion = 0.0

            for r in range(len(otros) + 1):
                for sub in combinations(otros, r):
                    sin_i = list(sub)
                    con_i = list(sub) + [i]

                    v_sin = self.funcion_caracteristica(sin_i)
                    v_con = self.funcion_caracteristica(con_i)

                    peso = (math.factorial(len(sin_i)) * math.factorial(n - len(sin_i) - 1)) / math.factorial(n)
                    contribucion += peso * (v_con - v_sin)

            self.valores_shapley[i] = contribucion

    def decidir_y_notificar(self):
        if self.model.p.modo_control == "shapley":
            if len(self.cola) > 0:
                if self.valores_shapley[0] > self.valores_shapley[1]:
                    self.estado_luces = "X_VERDE"
                elif self.valores_shapley[1] > self.valores_shapley[0]:
                    self.estado_luces = "Z_VERDE"
        else:
            # Semaforo tradicional de ciclo fijo (cambia cada 5 turnos)
            self.contador_fijo += 1
            if self.contador_fijo >= 5:
                if self.estado_luces == "X_VERDE":
                    self.estado_luces = "Z_VERDE"
                else:
                    self.estado_luces = "X_VERDE"
                self.contador_fijo = 0

        coalicion_ganadora = 0
        if self.estado_luces == "Z_VERDE":
            coalicion_ganadora = 1

        # Mandar mensaje INFORM a cada coche en cola
        for peticion in self.cola:
            vehiculo = self.model.buscar_vehiculo(peticion['sender'])
            if vehiculo != None:
                permiso = False
                if peticion['coalicion'] == coalicion_ganadora:
                    permiso = True

                mensaje = {
                    'performative': 'INFORM',
                    'ontology': 'estado_semaforo',
                    'sender': self.id,
                    'permiso_avanzar': permiso
                }
                vehiculo.buzon.append(mensaje)

    def step(self):
        self.procesar_buzon()
        self.formar_coaliciones()

        if self.model.p.modo_control == "shapley":
            self.calcular_shapley()

        self.decidir_y_notificar()