class Transformer:
    """Turns one model object into a plain dict for an API response.

    Subclasses implement transform(). Optional extra blocks are methods named
    include_<name>, switched on with set_default_includes(["<name>"]).
    Same idea as dslr/transformer.py in the work repo.
    """

    def __init__(self):
        self.transformed_data = {}
        self.default_includes = []
        self.item = None

    def transform(self, item):
        raise NotImplementedError(f"add transform method in {self.__class__.__name__}")

    def get_item(self, item):
        self.item = item
        self.transformed_data = self.transform(item)
        for include in self.default_includes:
            method = getattr(self, f"include_{include}", None)
            if not callable(method):
                raise Exception(f"include_{include} method not found in {self.__class__.__name__}")
            self.transformed_data[include] = method()
        return self.transformed_data

    def get_items(self, items):
        return [self.get_item(item) for item in items]

    def set_default_includes(self, includes):
        available = {name[len("include_"):] for name in dir(self) if name.startswith("include_")}
        unavailable = set(includes) - available
        if unavailable:
            raise Exception(f"Includes {sorted(unavailable)} not available in {self.__class__.__name__}")
        self.default_includes = list(includes)
        return self
