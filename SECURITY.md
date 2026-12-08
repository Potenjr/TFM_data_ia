# Política de seguridad

## Versiones soportadas

| Versión | Soportada |
|---|---|
| 1.x | Sí |

## Notificar una vulnerabilidad

No abras un issue público para problemas de seguridad. Notifícalos de forma
privada al mantenedor en `potenjr4@gmail.com` indicando:

- una descripción del problema y su impacto;
- los pasos para reproducirlo;
- la versión o commit afectado;
- cualquier corrección propuesta.

Recibirás un acuse de recibo en un plazo de 5 días laborables. Una vez confirmado
el problema, se acordará la corrección y una fecha de divulgación coordinada.

## Controles de seguridad del repositorio

- Las dependencias están fijadas en `requirements.txt`, `requirements-dev.txt` y
  `pyproject.toml`.
- CI ejecuta `pip-audit` contra los requisitos de runtime en cada push.
- CI ejecuta `detect-secrets` contra la baseline versionada.
- El contenedor se ejecuta como usuario no root (UID/GID 999) y tiene health
  check.
- Los secretos se leen de variables de entorno y nunca se versionan; Git ignora
  los ficheros `.env`.
- La API solo expone inferencia y no ejecuta código proporcionado por el usuario.
