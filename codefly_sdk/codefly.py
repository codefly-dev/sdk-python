from collections.abc import Mapping
from ipaddress import IPv4Address
from urllib.parse import urlparse
import os
import yaml
from typing import Optional, Dict
from pydantic import BaseModel

from codefly_sdk.fixture import (FixtureCollisionError, FixtureError, FixturePrincipal, FixtureSelection,
                                 ProvidedFixture, UnknownFixtureError, UnknownPrincipalError, fixture)


class Service(BaseModel):
    name: Optional[str] = None
    version: Optional[str] = None
    module: Optional[str] = None
    domain: Optional[str] = None
    namespace: Optional[str] = None
    agent: Optional[dict] = None
    dependencies: Optional[list] = None
    provider_dependencies: Optional[list] = None
    endpoints: Optional[list] = None
    spec: Optional[dict] = None


current_service = None


def load_service_configuration() -> Optional[Service]:
    global current_service
    return current_service


def get_unique() -> str:
    return f"{get_module()}{get_service()}"


def init(init_dir: Optional[str] = None):
    """Load the service configuration from the service.codefly.yaml file or up"""
    if not init_dir:
        init_dir = os.getcwd()
    configuration_path = find_service_configuration_path(init_dir)
    if configuration_path:
        load_service(configuration_path)


def load_service(configuration_path: str):
    """Load service."""
    with open(configuration_path, 'r') as f:
        global current_service
        current_service = Service(**yaml.safe_load(f))


def find_service_dir(d: str) -> Optional[str]:
    p = find_service_configuration_path(d)
    if p:
        return os.path.dirname(p)
    return None


def find_service_configuration_path(d: str) -> Optional[str]:
    """Find service in directory or up."""
    current_dir = d
    while current_dir:
        file_path = os.path.join(current_dir, 'service.codefly.yaml')
        if os.path.isfile(file_path):
            return file_path
        else:
            current_dir = os.path.dirname(current_dir)
    return None


def runtime_context() -> str:
    return os.getenv("CODEFLY__RUNTIME_CONTEXT")


def listen_host(environ: Optional[Mapping[str, str]] = None) -> Optional[str]:
    """Return the native listener address selected by the runtime, if present.

    An absent setting preserves container and older agent defaults. A supplied
    but invalid setting must never silently widen the bind address.
    """
    env = os.environ if environ is None else environ
    if "CODEFLY_LISTEN_HOST" not in env:
        return None
    host = env["CODEFLY_LISTEN_HOST"]
    if isinstance(host, str):
        try:
            if IPv4Address(host).is_loopback:
                return host
        except ValueError:
            pass
    raise ValueError("CODEFLY_LISTEN_HOST must be an IPv4 loopback address")


def get_module() -> str:
    module = os.getenv("CODEFLY__MODULE")
    if module:
        return module
    return load_service_configuration().module


def get_service() -> str:
    service = os.getenv("CODEFLY__SERVICE")
    if service:
        return service
    return load_service_configuration().name


def get_version() -> str:
    version = os.getenv("CODEFLY__SERVICE_VERSION")
    if version:
        return version
    return load_service_configuration().version


def is_local() -> bool:
    return os.getenv("CODEFLY_ENVIRONMENT") == "local"


class Endpoint(BaseModel):
    address: str
    host: str
    port_address: str
    port: int


def endpoint(module: Optional[str] = None, service: Optional[str] = None, name: Optional[str] = None,
             api: Optional[str] = None) -> Optional[Endpoint]:
    """Get the endpoint from the environment variable"""
    if not service:
        service = get_service()
    if not module:
        module = get_module()

    key = f"CODEFLY__ENDPOINT__{module}__{service}"
    if not name and api:
        name = api
    if not api and name:
        api = name
    key = f"{key}__{name}__{api}".upper()
    if key not in os.environ:
        return None
    address = os.environ[key]
    tokens = address.split(":")
    if len(tokens) == 2:
        host, port = tokens
    else:
        parsed_url = urlparse(address)
        host, port = parsed_url.hostname, parsed_url.port
    return Endpoint(host=host, address=address, port_address=f":{port}", port=int(port))


def in_runtime_mode() -> bool:
    """Returns true if we are in running mode."""
    key = "CODEFLY__RUNNING"
    return os.getenv(key) is not None


def configuration(name: str = None, key: str = None, service: Optional[str] = None,
                  module: Optional[str] = None) -> Optional[str]:
    if not name:
        raise KeyError("name is required")
    if not key:
        raise KeyError("key is required")
    if service:
        return _get_service_configuration(service, name, key, module=module)
    return _get_workspace_configuration(name, key)


def secret(name: str = None, key: str = None, service: Optional[str] = None, module: Optional[str] = None) -> \
        Optional[str]:
    if not name:
        raise KeyError("name is required")
    if not key:
        raise KeyError("key is required")
    if service:
        return _get_service_configuration(service, name, key, module=module, is_secret=True)
    return _get_workspace_configuration(name, key, is_secret=True)


def name_to_env_key(name: str) -> str:
    """Spell a configuration group or key the way Codefly injects it.

    Core derives every configuration variable with ``NameToKey``: dashes become
    underscores and the result is upper-cased. A group such as ``work-context``
    or a key such as ``authority-jwks-url`` therefore arrives as
    ``WORK_CONTEXT`` and ``AUTHORITY_JWKS_URL``, and a lookup that keeps the
    dash finds nothing.
    """
    return name.replace("-", "_").upper()


def unique_to_env_key(unique: str) -> str:
    env_key = unique.replace("/", "__")
    # Replace - by _ as they are not great for env
    env_key = env_key.replace("-", "_")
    return env_key.upper()


def _get_service_configuration(service: str, name: str, key: str, module: Optional[str] = None,
                               is_secret: bool = False) -> Optional[str]:
    if not module:
        module = get_module()
    unique = f"{module}/{service}"
    env_key = unique_to_env_key(unique)
    env_key = f"{env_key}__{name_to_env_key(name)}__{name_to_env_key(key)}"
    prefix = "CODEFLY__SERVICE_CONFIGURATION"
    if is_secret:
        prefix = "CODEFLY__SERVICE_SECRET_CONFIGURATION"
    key = f"{prefix}__{env_key}"
    key = key.upper()
    return os.getenv(key)


def _get_workspace_configuration(name: str, key: str,
                                 is_secret: bool = False) -> Optional[str]:
    env_key = f"{name_to_env_key(name)}__{name_to_env_key(key)}"
    prefix = "CODEFLY__WORKSPACE_CONFIGURATION"
    if is_secret:
        prefix = "CODEFLY__WORKSPACE_SECRET_CONFIGURATION"
    key = f"{prefix}__{env_key}"
    key = key.upper()
    return os.getenv(key)


def user_id_from_headers(headers: Dict[str, str]) -> Optional[str]:
    return headers.get("X-CODEFLY-USER-ID")


def user_email_from_headers(headers: Dict[str, str]) -> Optional[str]:
    return headers.get("X-CODEFLY-USER-EMAIL")


def user_name_from_headers(headers: Dict[str, str]) -> Optional[str]:
    return headers.get("X-CODEFLY-USER-NAME")


def user_given_name_from_headers(headers: Dict[str, str]) -> Optional[str]:
    return headers.get("X-CODEFLY-USER-GIVEN-NAME")


def user_family_name_from_headers(headers: Dict[str, str]) -> Optional[str]:
    return headers.get("X-CODEFLY-USER-FAMILY-NAME")
