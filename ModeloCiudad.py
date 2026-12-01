from collections import deque

import agentpy as ap

from AgenteVehiculo import AgenteVehiculo
from AgenteSemaforo import AgenteSemaforo


class ModeloCiudad(ap.Model):

    def setup(self):
        # Cada calle conecta una entrada con una salida en el sentido de las flechas.
        self.calles = [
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
        self.semaforos_por_pos = {}
        for semaforo, cruce in zip(self.semaforos, cruces):
            semaforo.pos = list(cruce)
            self.semaforos_por_pos[tuple(cruce)] = semaforo

        self.grafo_calles = {}
        for calle in self.calles:
            eje = 0 if calle['coalicion'] == 0 else 2
            eje_fijo = 2 - eje
            cruces_calle = [
                tuple(cruce) for cruce in cruces
                if cruce[eje_fijo] == calle['pos_i'][eje_fijo]
            ]
            cruces_calle.sort(key=lambda cruce: cruce[eje], reverse=calle['dir'][eje] < 0)
            nodos = [tuple(calle['pos_i']), *cruces_calle, tuple(calle['pos_f'])]
            for origen, destino in zip(nodos, nodos[1:]):
                self.grafo_calles.setdefault(origen, []).append(destino)

        # Circuitos cerrados del grafo.
        self.circuitos = set()
        def buscar_circuitos(inicio, camino):
            for vecino in self.grafo_calles.get(camino[-1], ()):
                if vecino == inicio:
                    self.circuitos.add(frozenset(zip(camino, camino[1:] + [inicio])))
                elif vecino in self.semaforos_por_pos and vecino not in camino:
                    buscar_circuitos(inicio, camino + [vecino])
        for cruce in self.semaforos_por_pos:
            buscar_circuitos(cruce, [cruce])

        self.salidas = [tuple(calle['pos_f']) for calle in self.calles]
        self.vehiculos = ap.AgentList(self, 0, AgenteVehiculo)
        self.completados = 0

    def buscar_ruta_bfs(self, entrada, salida):
        pendientes = deque([entrada])
        anterior = {entrada: None}

        while pendientes:
            nodo = pendientes.popleft()
            if nodo == salida:
                ruta = []
                while nodo is not None:
                    ruta.append(nodo)
                    nodo = anterior[nodo]
                return ruta[::-1]

            for vecino in self.grafo_calles.get(nodo, ()):
                if vecino not in anterior:
                    anterior[vecino] = nodo
                    pendientes.append(vecino)

        return None

    def contar_autos_en_ruta(self, calle):
        return sum(not v.objetivo and v.pos_i == calle['pos_i'] for v in self.vehiculos)

    def generar_vehiculos(self):
        # Sortear el orden de las entradas manteniendo la tasa de cada eje.
        entradas = list(self.calles)
        self.random.shuffle(entradas)
        for calle in entradas:
            if self.contar_autos_en_ruta(calle) >= self.p.max_autos_calle:
                continue

            prob = self.p.tasa_x if calle['coalicion'] == 0 else self.p.tasa_z
            if self.random.random() >= prob:
                continue
            if not self.espacio_libre(calle['pos_i'], calle['dir'], -1):
                continue

            salida = self.random.choice(self.salidas)
            ruta = self.buscar_ruta_bfs(tuple(calle['pos_i']), salida)
            if ruta is not None:
                coche = AgenteVehiculo(self)
                coche.asignar_ruta(ruta)
                self.vehiculos.append(coche)

    def cupo_circuito(self, vehiculo):
        i = vehiculo.indice_destino
        entrada = (vehiculo.ruta[i - 1], vehiculo.ruta[i])
        salida = (vehiculo.ruta[i], vehiculo.ruta[i + 1])
        for circuito in self.circuitos:
            if salida not in circuito or entrada in circuito:
                continue
            ocupados = 0
            for v in self.vehiculos:
                if v.objetivo or v.id == vehiculo.id:
                    continue
                j = v.indice_destino
                tramo = (v.ruta[j - 1], v.ruta[j])
                if tramo in circuito:
                    ocupados += 1
                elif j + 1 < len(v.ruta):
                    siguiente = (v.ruta[j], v.ruta[j + 1])
                    distancia = sum(abs(a - b) for a, b in zip(v.pos, v.ruta[j]))
                    if siguiente in circuito and distancia < 24:
                        ocupados += 1
            # Reservar espacio en el circuito antes de admitir nuevos coches.
            if ocupados >= 2 * len(circuito):
                return False
        return True

    def espacio_libre(self, posicion, dir_vec, ignorar_id, distancia_min=16.0):
        for v in self.vehiculos:
            if v.objetivo or v.id == ignorar_id:
                continue
            # El centro del cruce solo puede estar ocupado por un coche.
            if v.pos == posicion:
                return False
            if v.dir == dir_vec:
                dx = abs(v.pos[0] - posicion[0])
                dz = abs(v.pos[2] - posicion[2])
                if dx < distancia_min and dz < distancia_min:
                    return False
        return True

    def obtener_semaforo_adelante(self, vehiculo):
        # Un coche en el centro sigue notificando al semáforo hasta salir del cruce.
        semaforo_actual = self.semaforos_por_pos.get(tuple(vehiculo.pos))
        if semaforo_actual is not None:
            return semaforo_actual
        return self.semaforos_por_pos.get(vehiculo.ruta[vehiculo.indice_destino])

    def buscar_vehiculo(self, id_buscado):
        for v in self.vehiculos:
            if v.id == id_buscado:
                return v
        return None

    def step(self):
        #Nacen nuevos coches respetando el limite por calle
        self.generar_vehiculos()

        #Los coches buscan su semaforo y le mandan REQUEST si estan en rango
        for v in self.vehiculos:
            if v.objetivo == False:
                sem = self.obtener_semaforo_adelante(v)
                if sem != None:
                    v.calcular_eta(sem.pos)
                    if 0 <= v.eta <= self.p.rango_deteccion:
                        v.enviar_request(sem)
                    else:
                        v.permiso_avanzar = True
                else:
                    v.eta = 999
                    v.permiso_avanzar = True

        #Cada semaforo decide con Shapley y responde INFORM
        self.semaforos.step()

        #Los coches leen su buzon y avanzan
        self.vehiculos.step()

        #Contar los que llegaron a pos_f y quitarlos
        activos = []
        for v in self.vehiculos:
            if v.objetivo == True:
                self.completados += 1
            else:
                activos.append(v)

        self.vehiculos = ap.AgentList(self, activos)

        #Guardar metricas del paso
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
        