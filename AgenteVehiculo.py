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
        # Distancia en pasos de 8 unidades hasta el centro del cruce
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
        self.verificar_objetivo()

        if not self.objetivo and tuple(self.pos) == self.ruta[self.indice_destino]:
            self.indice_destino += 1
            self.orientar_hacia_destino()
