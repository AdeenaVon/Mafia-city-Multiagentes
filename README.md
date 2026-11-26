# Mafia City — escenario 3D en PyOpenGL

Esta versión conserva el modelo Mafia Car que proporcionaste y recrea la ciudad con geometría OBJ/MTL sencilla. Las calles y pasos peatonales se generan con OpenGL.

## Instalación

1. Extrae **todo el contenido** del ZIP directamente dentro de la carpeta `Traffic Motor Py` (donde tienes `.venv`).
2. Sobrescribe `main.py`, `Carro.py` y `objloader.py` con los de este paquete cuando Windows lo solicite. Se recomienda guardar una copia de los archivos antiguos.
3. Abre la terminal en `Traffic Motor Py` con el entorno virtual activo.
4. Si hace falta: `python -m pip install -r requirements.txt`
5. Ejecuta: `python main.py`

## Controles

| Tecla | Acción |
|---|---|
| W | Avanzar |
| S | Retroceder |
| A / D | Girar el carro |
| Flechas izquierda/derecha | Rotar cámara |
| Flechas arriba/abajo | Subir o bajar cámara |
| Rueda del mouse | Zoom |
| R | Reiniciar carro |
| P | Mostrar/ocultar ejes |
| ESC | Salir |

## Mapa

- **9 intersecciones** en las coordenadas X/Z `[-72, 0, 72]`.
- **Plaza y fuente en la manzana (-36,-36)**; la intersección central `(0,0)` queda libre.
- Calles bidireccionales de 16 unidades, pasos peatonales, aceras elevadas y marcas de carril.
- Edificios Art Déco simplificados, comercios con toldos, banco con columnas, jardineras, semáforos y farolas.
- Tres autos estacionados se encuentran sobre calles; el automóvil controlable también comienza sobre una calle.
- El automóvil controlable no puede atravesar el interior de las manzanas; la comprobación de camino es sencilla, basada en la posición del centro del coche.

## Archivos

- `main.py`: ventana, cámara y controles.
- `Carro.py`: movimiento y render de carrocería y ruedas separadas.
- `City.py`: distribución del escenario, carreteras y colocación de props.
- `objloader.py`: cargador simple OBJ/MTL, colores y texturas PNG.
- `MafiaCar/`: archivos aportados por el usuario; la carrocería fue filtrada para evitar ruedas duplicadas.
- `CityAssets/`: modelos 3D originales generados para este proyecto.
- `vista_previa_aproximada.png`: vista de orientación generada con un visualizador simplificado, **no es una captura real de Pygame**.

## Notas

Los semáforos son decoración (no regulan el tráfico), las farolas y ventanas usan colores cálidos y una emisión visual simple, sin iluminación física de cada lámpara. El movimiento es una demostración de controles, no una simulación física detallada.

La geometría del vehículo y las tres imágenes PNG fueron aportadas por ti. Conserva la licencia y la atribución originales del modelo Mafia Car si distribuyes el proyecto.
