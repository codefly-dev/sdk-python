# codefly SDK

## Bind a native listener

Use `codefly.listen_host()` for the bind address of a service's secondary gRPC
and Connect listeners. Pass the selected address to the local Connect relay
as its gRPC upstream too. Use `codefly.endpoint()` for remote services.

The FastAPI agent sets `CODEFLY_LISTEN_HOST` for native launches with secondary
listeners. A missing setting returns `None` so container launches and earlier
agents retain their defaults. Absence gives no guarantee of loopback isolation.
A blank, malformed or non-loopback IPv4 setting raises `ValueError`, as does
an IPv6 setting. Passing an environment mapping replaces the process environment
for this lookup, including when the mapping is empty.

## Access endpoints

## Access provider information

## Authenticate as a fixture principal

A test resolves a seeded identity by role against the manifests of the packages
the workspace composes, instead of hardcoding one:

```python
principal = codefly.fixture().principal("super_admin")
```

A package bump that renames or drops the principal then fails at resolution,
naming the roles the fixture does seed.

## Development

### Run the tests

```shell
poetry run pytest -v -s
```

CI runs the suite against the installed package on Python 3.12. OpenSSL is
required for the TLS handshake tests.

### Publishing

Setup the token
```shell
poetry config pypi-token.pypi ${TOKEN}
```

Build
```shell
poetry build
```

Publish
```shell
poetry publish
```
