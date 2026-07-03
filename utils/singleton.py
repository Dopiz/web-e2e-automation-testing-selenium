class SingletonMeta(type):
    """Each class gets one cached instance.

    `__init__` is re-invoked on every call (not just the first) so classes can validate repeated construction
    arguments — e.g. ConfigHelper raising on a conflicting `env`. Implementations must keep `__init__`
    idempotent: guard any state assignment with a `hasattr` check.
    """

    _instances = {}

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super().__call__(*args, **kwargs)
        else:
            cls._instances[cls].__init__(*args, **kwargs)
        return cls._instances[cls]
