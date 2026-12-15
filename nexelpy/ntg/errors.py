class NtgError(Exception):
    """Base error for the .ntg toolchain."""

    def __init__(self, message, path=None, line=None, column=None):
        self.message = message
        self.path = path
        self.line = line
        self.column = column
        super().__init__(self._format())

    def _format(self):
        location = ""
        if self.path is not None:
            location = str(self.path)
            if self.line is not None:
                location += f":{self.line}"
                if self.column is not None:
                    location += f":{self.column}"
            location += ": "
        return f"{location}{self.message}"


class NtgSyntaxError(NtgError):
    """Raised when a .ntg file cannot be parsed."""


class NtgBuildError(NtgError):
    """Raised when a .ntg file parses but cannot be turned into Python."""
