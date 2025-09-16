from typing import Any

class _MarkDecorator:
    def __call__(self, *args: Any, **kwargs: Any) -> Any: ...
    def __getattr__(self, name: str) -> "_MarkDecorator": ...

mark: _MarkDecorator
