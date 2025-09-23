from __future__ import annotations

from typing import Any, Callable, Dict, Optional

try:  # pragma: no cover - prefer the real dependency when available
    from pydantic import BaseModel, ConfigDict, Field  # type: ignore
except ModuleNotFoundError:  # pragma: no cover - minimal fallback for test environments

    class ConfigDict(dict):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)

    class _FieldInfo(dict):
        __slots__ = ()

    def Field(
        default: Any = None,
        *,
        alias: Optional[str] = None,
        default_factory: Optional[Callable[[], Any]] = None,
    ) -> _FieldInfo:
        info = _FieldInfo()
        if alias is not None:
            info["alias"] = alias
        if default_factory is not None:
            info["default_factory"] = default_factory
        if "default" not in info:
            info["default"] = default
        return info

    class BaseModelMeta(type):
        def __new__(mcls, name, bases, namespace):
            annotations = dict(namespace.get("__annotations__", {}))
            field_meta: Dict[str, _FieldInfo] = {}
            for attr, value in list(namespace.items()):
                if isinstance(value, _FieldInfo):
                    field_meta[attr] = value
                    namespace.pop(attr)
            cls = super().__new__(mcls, name, bases, namespace)
            cls.__annotations__ = annotations

            aliases: Dict[str, str] = {}
            defaults: Dict[str, Any] = {}
            factories: Dict[str, Callable[[], Any]] = {}

            for base in bases:
                aliases.update(getattr(base, "__aliases__", {}))
                defaults.update(getattr(base, "__defaults__", {}))
                factories.update(getattr(base, "__default_factories__", {}))

            for field in annotations:
                info = field_meta.get(field)
                if info:
                    alias = info.get("alias")
                    if alias is not None:
                        aliases[field] = alias
                    if info.get("default_factory") is not None:
                        factories[field] = info["default_factory"]
                    else:
                        defaults[field] = info.get("default")
                elif field in namespace:
                    defaults[field] = namespace[field]

            cls.__aliases__ = aliases
            cls.__defaults__ = defaults
            cls.__default_factories__ = factories
            return cls

    class BaseModel(metaclass=BaseModelMeta):
        __aliases__: Dict[str, str]
        __defaults__: Dict[str, Any]
        __default_factories__: Dict[str, Callable[[], Any]]

        def __init__(self, **kwargs):
            for field in self.__annotations__:
                if field in kwargs:
                    value = kwargs[field]
                elif field in self.__default_factories__:
                    value = self.__default_factories__[field]()
                else:
                    value = self.__defaults__.get(field)
                setattr(self, field, value)

        def model_dump(self, *, by_alias: bool = False) -> Dict[str, Any]:
            payload: Dict[str, Any] = {}
            for field in self.__annotations__:
                alias = self.__aliases__.get(field)
                key = alias if by_alias and alias else field
                value = getattr(self, field)
                if isinstance(value, BaseModel):
                    value = value.model_dump(by_alias=by_alias)
                elif isinstance(value, list):
                    value = [
                        item.model_dump(by_alias=by_alias) if isinstance(item, BaseModel) else item
                        for item in value
                    ]
                elif isinstance(value, dict):
                    value = {
                        k: v.model_dump(by_alias=by_alias) if isinstance(v, BaseModel) else v
                        for k, v in value.items()
                    }
                payload[key] = value
            return payload


__all__ = ["BaseModel", "ConfigDict", "Field"]
