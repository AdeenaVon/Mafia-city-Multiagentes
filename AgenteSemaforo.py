import math
import agentpy as ap
import numpy as np
import pandas as pd
from itertools import combinations

PESO_ESPERA = 0.25
VERDE_MINIMO = 4
ESPERA_MAXIMA = 20


class AgenteSemaforo(ap.Agent):

    def setup(self):
        # self. de ubicacion y estado
        self.pos = [0.0, 0.0, 0.0]
        self.estado_luces = "X_VERDE"  # "X_VERDE" o "Z_VERDE"

        # comunicacion
        self.buzon = []
        self.cola = []
        self.tiempo_verde = 0
        self.fase_pendiente = None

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
        self.coaliciones = {0: [], 1: []}

        for peticion in self.cola:
            # Solo contamos para Shapley los coches que vienen llegando o esperando (eta >= 3)
            if peticion['eta'] >= 3:
                grupo = peticion['coalicion']
                self.coaliciones[grupo].append(peticion)

    def funcion_caracteristica(self, subconjunto):
        valores = [0.0]
        for grupo in subconjunto:
            peticiones = self.coaliciones[grupo]
            if not peticiones:
                continue

            # El primer coche de la fila determina si hay espacio para avanzar
            primero = min(peticiones, key=lambda peticion: peticion['eta'])
            if primero['salida_libre']:
                espera = sum(peticion['tiempo_espera'] for peticion in peticiones)
                valores.append(len(peticiones) + PESO_ESPERA * espera)

        # Solo un eje puede tener paso a la vez
        return max(valores)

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

    def hay_coche_cruzando(self):
        if any(p['eta'] < 3 for p in self.cola):
            return True
        # Esperar a que los coches que salieron del centro liberen el cruce.
        return any(not v.objetivo and
                   sum(abs(a - b) for a, b in zip(v.pos, self.pos)) < 16
                   for v in self.model.vehiculos)

    def decidir_y_notificar(self):
        actual = 0 if self.estado_luces == "X_VERDE" else 1
        self.tiempo_verde += 1
        primeros = {g: min(ps, key=lambda p: p['eta'])
                    for g, ps in self.coaliciones.items() if ps}
        disponibles = [g for g, p in primeros.items() if p['salida_libre']]
        urgentes = [g for g in disponibles
                    if primeros[g]['tiempo_espera'] >= ESPERA_MAXIMA]

        # Priorizar la espera excesiva y, en los demas casos, Shapley.
        elegido = actual
        if urgentes:
            elegido = max(urgentes, key=lambda g: (primeros[g]['tiempo_espera'], g == actual))
        elif disponibles:
            elegido = max(disponibles, key=lambda g: (self.valores_shapley[g], g == actual))

        if self.fase_pendiente is None and elegido != actual and self.tiempo_verde >= VERDE_MINIMO:
            self.fase_pendiente = elegido
        if self.fase_pendiente is not None and not self.hay_coche_cruzando():
            if self.fase_pendiente in disponibles:
                actual = self.fase_pendiente
                self.estado_luces = "X_VERDE" if actual == 0 else "Z_VERDE"
                self.tiempo_verde = 0
            self.fase_pendiente = None

        for peticion in self.cola:
            vehiculo = self.model.buscar_vehiculo(peticion['sender'])
            if vehiculo != None:
                # Durante el cambio solo terminan de pasar los coches que ya entraron.
                permiso = peticion['eta'] < 3 or (
                    self.fase_pendiente is None and peticion['coalicion'] == actual)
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
        self.calcular_shapley()
        self.decidir_y_notificar()
