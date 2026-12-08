## ¿Qué cambia este PR?

<!-- Una o dos frases. Enlaza el issue si existe. -->

## Tipo de cambio

- [ ] Corrección de bug
- [ ] Nueva funcionalidad
- [ ] Cambio de datos o modelo
- [ ] Documentación
- [ ] CI/CD o infraestructura
- [ ] Refactor (sin cambio de comportamiento)

## Lista de comprobación

- [ ] `ruff check .` pasa
- [ ] `pytest -q` pasa y la cobertura se mantiene por encima del 60 %
- [ ] El comportamiento nuevo o modificado está cubierto por tests
- [ ] `scripts/smoke_train.py` se ejecuta si cambió el código de entrenamiento
- [ ] El manifiesto de datos está actualizado si cambió `data/gold`
- [ ] La model card y el registro están actualizados si cambió el campeón
- [ ] `CHANGELOG.md` está actualizado para cambios visibles al usuario
- [ ] No se suben secretos, credenciales ni ficheros de datos crudos grandes

## Evidencia

<!-- Comandos ejecutados, métricas antes/después, capturas o rutas de informes. -->
