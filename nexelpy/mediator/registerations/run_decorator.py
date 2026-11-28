from typing import Literal

class RunRegistry:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._before = []
            cls._instance._after = []
        return cls._instance

    def register(self, when: str, func):
        if when == "before":
            self._before.append(func)
        elif when == "after":
            self._after.append(func)
        else:
            raise ValueError("when must be 'before' or 'after'")

    def get_before(self):
        return self._before

    def get_after(self):
        return self._after

    def clear(self):
        self._before.clear()
        self._after.clear()



def Run(when: Literal["before", "after"]):
    def decorator(func):
        RunRegistry().register(when, func)
        return func
    return decorator