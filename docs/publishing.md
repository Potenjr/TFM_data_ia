# Publicación y distribución

## Repositorio GitHub

Remoto: <https://github.com/Potenjr/TFM_data_ia>

```bash
git remote -v
git push origin main
git push origin v1.0.0
```

El repositorio incluye el código, el Gold (2 MB), el registro de modelos
(≈0,8 MB), las ejecuciones, los resultados y la documentación. `data/bronze/` se
excluye por tamaño y se descarga de la fuente pública.

## Paquete Python (PyPI)

El paquete está definido en `pyproject.toml` (`football-intelligence==1.0.0`) con
entry points `football-intelligence`, `fi-train`, `fi-predict`, `fi-recommend`,
`fi-serve` y `fi-data`.

```bash
python -m build                 # dist/football_intelligence-1.0.0-py3-none-any.whl + sdist
twine check dist/*
twine upload dist/*             # requiere TWINE_USERNAME/__token__
```

Publicación automática: `.github/workflows/release.yml` en un tag `v*`. Configura
`PYPI_API_TOKEN` como secret (o trusted publishing en PyPI) y el job publica el
wheel y el sdist.

Verificación tras publicar:

```bash
pip install football-intelligence==1.0.0
football-intelligence --version
```

## Imagen Docker (Docker Hub)

```bash
docker build -t <usuario>/football-intelligence:1.0.0 .
docker tag <usuario>/football-intelligence:1.0.0 <usuario>/football-intelligence:latest
docker login
docker push <usuario>/football-intelligence:1.0.0
docker push <usuario>/football-intelligence:latest
```

Publicación automática: `release.yml` usa `DOCKERHUB_USERNAME` y
`DOCKERHUB_TOKEN`. Etiquetas: `1.0.0`, `1.0`, `latest` y el SHA del commit.

Verificación:

```bash
docker run --rm -p 8000:8000 <usuario>/football-intelligence:1.0.0
curl http://localhost:8000/health
```

> **Credenciales:** en este entorno no hay tokens de PyPI ni de Docker Hub
> configurados, por lo que el push real queda bloqueado hasta añadirlos. El
> wheel y la imagen se construyen y verifican localmente; los workflows están
> listos para publicar en cuanto existan los secretos.
