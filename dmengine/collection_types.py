"""Customized collection classes."""

import itertools
from typing import Self

from . import meta

__all__ = ['List', 'FlowList', 'Instances', 'StarInstances']


@meta.serializable
class List(list, metaclass=meta.EmptySlotsMeta):
    """YAML serializable list with type-preserving copy and getslice."""

    @staticmethod
    def _multi_representer(dumper, self):
        return dumper.represent_sequence('tag:yaml.org,2002:seq', self)

    def __init__(self, items=()) -> None:
        super().__init__(items)

    def __repr__(self) -> str:
        return f'{self.__class__.__name__}({super().__repr__()})'

    def __getslice__(self, start, end) -> Self:
        return self.__class__(super().__getslice__(start, end))

    def copy(self) -> Self:
        return self.__class__(item.copy() for item in self)


@meta.serializable
class FlowList(List):
    """List with flow-style YAML representation."""

    @staticmethod
    def _multi_representer(dumper, self):
        return dumper.represent_sequence('tag:yaml.org,2002:seq', self,
                                         flow_style=True)


class Instances(List):
    """List of instances created applying **kwargs to factory function."""

    new_item: type

    def __init__(self, items_kwargs=()) -> None:
        new_item = self.new_item
        items = (new_item(**kwargs) for kwargs in items_kwargs)
        super().__init__(items)

    def __repr__(self) -> str:
        items = ',\n '.join(map(repr, self))
        return f'[{items}]'


class StarInstances(List):
    """List of instances created applying *args to factory function."""

    new_item = None

    def __init__(self, items_args=()) -> None:
        items = itertools.starmap(self.new_item, items_args)
        super().__init__(items)

    def __repr__(self) -> str:
        items = ',\n '.join(map(repr, self))
        return f'[{items}]'
