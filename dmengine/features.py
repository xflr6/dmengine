"""Sets and multisets (bags) of predefined morphosyntactic feature values."""

import collections
from collections.abc import Container
import functools
import itertools
import operator
from typing import Self

from dmengine.vendor import oset

from . import meta
from . import tools

__all__ = ['FeatureSystem', 'FeatureSet', 'FeatureBag']


# TODO: refactor this module

class FeatureMeta(type):
    """Retrieve from last created feature system as default."""

    system = None

    def __call__(self, value=None):  # noqa: N804
        if value:
            key = self.system.get_key(value)
            self = self.system.mapping[key]
        return super().__call__()


class Feature(metaclass=FeatureMeta):
    """Hideable morphosyntactic feature."""

    __slots__ = ('visible',)

    def __init__(self, visible: bool = True) -> None:
        self.visible = visible

    def __nonempty__(self) -> bool:
        return self.visible

    def __eq__(self, other) -> bool:
        return self.__class__ is other.__class__

    def __ne__(self, other) -> bool:
        return self.__class__ is not other.__class__

    def __hash__(self) -> int:
        return hash(self.__class__)

    def __repr__(self) -> str:
        hidden = '' if self.visible else 'hidden '
        category = ' ' + self.category if self.category else ''
        return f'<{hidden}{self.value}{category} feature>'

    def __str__(self) -> str:
        return self.value if self.visible else f'_{self.value}_'

    def hide(self) -> None:
        if not self.visible:
            raise ValueError(f'Unable to hide {self!r}.')
        self.visible = False


class FeatureSetMeta(type):

    system = None

    def __call__(self, values, *, sortkey=operator.attrgetter('index')):  # noqa: N804
        if isinstance(values, self):
            return values.copy()

        if isinstance(values, str):
            values = values.replace(',', ' ').split()
        keys = map(self.system.get_key, values)
        features = (f() for f in map(self.system.mapping.__getitem__, keys))
        features = sorted(features, key=sortkey)
        return super().__call__(features)


@meta.serializable
class FeatureSet(metaclass=FeatureSetMeta):
    """Ordered set of morphosyntactic features."""

    features: type[Container] = oset.oset

    @staticmethod
    def _multi_representer(dumper, self):
        return dumper.represent_sequence('tag:yaml.org,2002:seq', self.values)

    @classmethod
    def from_features(cls, features) -> Self:
        return super(cls.__class__, cls).__call__(features)

    @classmethod
    def from_featuresets(cls, featuresets) -> Self:
        features = itertools.chain.from_iterable(fs.features for fs in featuresets)
        return cls.from_features(features)

    def __init__(self, features) -> None:
        self.features = self.features(features)

    def copy(self) -> Self:
        return self.from_features(f.__class__() for f in self.features)

    def __repr__(self) -> str:
        values = ' '.join(self.values)
        return f'{self.__class__.__name__}({values!r})'

    def __str__(self) -> str:
        return ' '.join(map(str, self.features))

    def __nonzero__(self) -> bool:
        return bool(self.features)

    def __len__(self) -> int:
        return len(self.features)

    def issubset(self, other) -> bool:
        return self.features <= other.features

    def issubset_visible(self, other) -> bool:
        return self.features <= other.visible

    def hascommon(self, other) -> bool:
        return not self.features.isdisjoint(other.features)

    def _clearlazy(self):
        attrs = self.__dict__
        for name in ('values', 'visible', 'values_visible'):
            if name in attrs:
                del attrs[name]

    @functools.cached_property
    def values(self):
        return [f.value for f in self.features]

    @functools.cached_property
    def visible(self):
        return self.features.__class__(f for f in self.features if f.visible)

    @functools.cached_property
    def values_visible(self):
        return [f.value for f in self.features if f.visible]

    @property
    def by_category(self, *, groupkey=operator.attrgetter('category')):
        features = sorted(self.features, key=groupkey)
        mapping = {k: [f.value for f in g]
                   for k, g in itertools.groupby(features, groupkey)}
        return [mapping.get(c, []) for c in self.__class__.system.categories]

    @property
    def by_specificity(self, *, groupkey=operator.attrgetter('specificity')):
        features = sorted(self.features, key=groupkey)
        mapping = {k: [f.value for f in g]
                   for k, g in itertools.groupby(features, groupkey)}
        return [mapping.get(c, []) for c in self.__class__.system.specificities]

    def add(self, other) -> None:
        self._clearlazy()
        self.features |= other.features

    def remove(self, other, *, discard: bool = False) -> None:
        if not discard and not other.features <= self.features:
            raise KeyError
        self._clearlazy()
        self.features -= other.features

    def consume(self, other) -> None:
        if not other.features <= self.features:
            raise KeyError
        self._clearlazy()
        for f in other.features & self.features:
            f.hide()


class FeatureBag(FeatureSet):
    """Ordered bag of morphosyntactic features."""

    features: type[Container] = list

    def issubset(self, other) -> bool:
        return all(map(other.features.__contains__, self.features))

    def issubset_visible(self, other) -> bool:
        return all(map(other.visible.__contains__, self.features))

    def hascommon(self, other) -> bool:
        return any(map(other.features.__contains__, self.features))

    def add(self, other) -> None:
        self._clearlazy()
        self.features += other.features

    def remove(self, other, *, discard: bool = False) -> None:
        if not discard and not self.issubset(other):
            raise KeyError
        self._clearlazy()
        if discard:
            for f in other.features:
                try:
                    self.features.remove(f)
                except ValueError:
                    pass
        else:
            for f in other.features:
                self.features.remove(f)

    def consume(self, other) -> None:
        if not self.issubset(other):
            raise KeyError
        self._clearlazy()
        for f in other.features:
            for s in self.features:
                if s == f and s.visible:
                    s.hide()
                    break
            else:
                raise ValueError


@meta.serializable
class FeatureSystem:
    """Collection of defined morphosyntactic features values."""

    Feature = Feature

    FeatureSet = FeatureSet

    FeatureBag = FeatureBag

    @staticmethod
    def _representer(dumper, self):
        result = [collections.OrderedDict([('value', f.value),
                                           ('category', f.category),
                                           ('specificity', f.specificity),
                                           ('name', f.name)])
                  for f in self.mapping.values()]
        return dumper.represent_sequence('tag:yaml.org,2002:seq', result)

    def __init__(self, features_kwargs=(), *, always_bag: bool = False) -> None:
        class Feature(self.Feature):
            __slots__ = ()
            system = self

        self.Feature = Feature

        self.mapping = collections.OrderedDict()
        for index, kwargs in enumerate(features_kwargs):
            f = self.create_feature(index, **kwargs)
            self.mapping[f.key] = f
        if not len(self.mapping) == len(features_kwargs):
            raise ValueError(f'{self!r} no uniqueness.')

        self.specificities = sorted({f.specificity for f in self.mapping.values()},
                                    reverse=True)

        self.categories = tools.uniqued(f.category for f in self.mapping.values())

        class FeatureSet(self.FeatureSet):
            system = self

        class FeatureBag(self.FeatureBag):
            system = self

        self.FeatureSet = FeatureSet
        self.FeatureBag = FeatureBag

        FeatureMeta.system = FeatureSetMeta.system = self

        self.always_bag = bool(always_bag)
        if always_bag:
            # change the base of already referenced class
            FeatureSet.__bases__ = (FeatureBag,)
            FeatureSet.__name__ = 'FeatureBag'

    def __len__(self) -> int:
        return len(self.mapping)

    def __iter__(self):
        return iter(self.mapping.values())

    def __getitem__(self, index):
        return list(self.mapping.values())[index]

    _tdrop = ' ,;'
    _trans = (str.maketrans('', '', _tdrop),)

    @staticmethod
    def create_value(value, _trans=_trans) -> str:
        if isinstance(value, int):
            return f'{value:+d}'
        return str(value).translate(*_trans)

    @staticmethod
    def get_key(value) -> str:
        return str(value).lower().lstrip('+')

    def create_feature(self, index, value, category=None, specificity=0, name=None):
        value = self.create_value(value)
        if not value:
            raise ValueError(f'{self!r} empty value.')

        name = str(name).title() if name else self.derive_name(value)

        class Feature(self.Feature):
            __slots__ = ()

        Feature.__name__ = f'{name}Feature'
        Feature.name = name
        Feature.index = int(index)
        Feature.key = self.get_key(value)
        Feature.value = value
        Feature.category = str(category).lower() if category else ''
        Feature.specificity = int(specificity)
        return Feature

    _derive_replaces = [[('+', 'plus'), ('-', 'minus')],
                        [('1', 'first'), ('2', 'second'), ('3', 'third')],
                        [('sg', 'singular'), ('du', 'dual'), ('pl', 'plural')]]

    @classmethod
    def derive_name(cls, value) -> str:

        def iterparts(value):
            for srpl in cls._derive_replaces:
                for s, r in srpl:
                    if value.startswith(s):
                        yield r
                        value = value.removeprefix(s)
                        # inner replacements lists should be mutually exclusive
                        break
            yield value

        return ''.join(p.title() for p in iterparts(value))
