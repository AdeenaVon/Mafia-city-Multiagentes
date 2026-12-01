import agentpy as ap


class AgenteVehiculo(ap.Agent):

    def setup(self):
        # self. de ubicacion en coordenadas
        self.pos = [0.0, 0.0, 0.0]
        self.pos_anterior = [0.0, 0.0, 0.0]
        self.pos_i = [0.0, 0.0, 0.0]    #inical
        self.pos_f = [0.0, 0.0, 0.0]    #final
        self.dir = [0.0, 0.0, 0.0]  # [8,0,0] derecha, [-8,0,0] izquierda, [0,0,8] abajo, [0,0,-8] arriba

        self.ruta = []
        self.indice_destino = 1

        # comunicacion con semaforo
        self.buzon = []
        self.eta = 999
        self.permiso_avanzar = True
        self.tiempo_espera = 0
        self.semaforo_espera = None

        # movimiento
        self.moviendose = False
        self.objetivo = False

        # para shapley (0 = horizontal eje X, 1 = vertical eje Z)
        self.coalicion = 0

    def asignar_ruta(self, ruta):
        self.ruta = ruta
        self.indice_destino = 1
        self.pos_i = list(ruta[0])
        self.pos = list(ruta[0])
        self.pos_anterior = list(ruta[0])
        self.pos_f = list(ruta[-1])
        self.orientar_hacia_destino()

    def orientar_hacia_destino(self):
        destino = self.ruta[self.indice_destino]
        dx = destino[0] - self.pos[0]
        dz = destino[2] - self.pos[2]
        distancia = abs(dx) + abs(dz)
        self.dir = [8.0 * dx / distancia, 0.0, 8.0 * dz / distancia]
        self.coalicion = 0 if dx else 1

    def calcular_eta(self, pos_semaforo):
        # Reiniciar la espera al cambiar de interseccion
        if self.semaforo_espera != tuple(pos_semaforo):
            self.semaforo_espera = tuple(pos_semaforo)
            self.tiempo_espera = 0

        # Distancia en pasos de 8 unidades hasta el centro del cruce
        dx = abs(pos_semaforo[0] - self.pos[0]) / 8.0
        dz = abs(pos_semaforo[2] - self.pos[2]) / 8.0
        self.eta = int(round(dx + dz))

    def salida_libre(self):
        # Revisar el espacio despues del cruce segun la ruta del coche
        cruce = self.ruta[self.indice_destino]
        destino = self.ruta[self.indice_destino + 1]
        dx = destino[0] - cruce[0]
        dz = destino[2] - cruce[2]
        distancia = abs(dx) + abs(dz)
        direccion = [8.0 * dx / distancia, 0.0, 8.0 * dz / distancia]
        salida = [cruce[i] + direccion[i] for i in range(3)]
        return (self.model.espacio_libre(salida, direccion, self.id)
                and self.model.cupo_circuito(self))

    def enviar_request(self, semaforo):
        mensaje = {
            'performative': 'REQUEST',
            'ontology': 'solicitud_paso',
            'sender': self.id,
            'eta': self.eta,
            'coalicion': self.coalicion,
            'moviendose': self.moviendose,
            'tiempo_espera': self.tiempo_espera,
            'salida_libre': self.salida_libre() if self.eta >= 3 else True
        }
        semaforo.buzon.append(mensaje)

    def procesar_buzon(self):
        for mensaje in self.buzon:
            if mensaje['performative'] == 'INFORM':
                self.permiso_avanzar = mensaje['permiso_avanzar']

        self.buzon = []

    def moverse(self):
        # Guardar posicion anterior para el grafico se tome su tiempo
        self.pos_anterior = list(self.pos)

        siguiente_pos = [
            self.pos[0] + self.dir[0],
            self.pos[1] + self.dir[1],
            self.pos[2] + self.dir[2]
        ]

        # Frenar en eta == 3 (24 unidades antes del centro, justo atras de las lineas peatonales)
        if self.eta == 3 and self.permiso_avanzar == False:
            self.moviendose = False
            return

        # No entrar al cruce si no hay espacio para salir
        if self.eta == 3 and not self.salida_libre():
            self.moviendose = False
            return

        # Verificar espacio libre solo contra coches en su mismo carril/direccion
        if self.model.espacio_libre(siguiente_pos, self.dir, self.id, distancia_min=16.0) == True:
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

        # Acumular pasos detenido antes de la interseccion
        if 3 <= self.eta <= self.model.p.rango_deteccion and not self.moviendose:
            self.tiempo_espera += 1

        self.verificar_objetivo()

        if not self.objetivo and tuple(self.pos) == self.ruta[self.indice_destino]:
            self.indice_destino += 1
            self.orientar_hacia_destino()
