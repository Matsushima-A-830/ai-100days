class Repository:
    """Abstract key-value repository."""

    def get(self, key):
        raise NotImplementedError

    def put(self, key, value):
        raise NotImplementedError
