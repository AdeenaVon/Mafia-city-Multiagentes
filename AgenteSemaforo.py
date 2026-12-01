import math
import agentpy as ap
import numpy as np
import pandas as pd
from itertools import combinations

PESO_ESPERA = 0.25


class AgenteSemaforo(ap.Agent):

    def setup(self):
        # self. de ubicacion y estado
        self.pos = [0.0, 0.0, 0.0]
        self.estado_luces = "X_VERDE"  # "X_VERDE" o "Z_VERDE"

        # comunicacion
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
        # Revisa si algun coche ya paso la linea de alto (eta 0, 1 o 2) y sigue en medio del cruce
        for peticion in self.cola:
            if peticion['eta'] < 3:
                return True
        return False

    def decidir_y_notificar(self):
        # Solo cambia de luz si nadie esta a la mitad del cruce
        if self.cola and not self.hay_coche_cruzando():
            if self.valores_shapley[0] > self.valores_shapley[1]:
                self.estado_luces = "X_VERDE"
            elif self.valores_shapley[1] > self.valores_shapley[0]:
                self.estado_luces = "Z_VERDE"

        coalicion_ganadora = 0
        if self.estado_luces == "Z_VERDE":
            coalicion_ganadora = 1

        # Mandar mensaje INFORM a los de la cola para que pasem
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
        self.calcular_shapley()
        self.decidir_y_notificar()
