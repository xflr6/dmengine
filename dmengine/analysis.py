"""Load an analysis config file, calculate it, and save the results."""

import collections
import logging
from typing import Self

import yaml

from . import calculation
from . import collection_types
from . import features
from . import readjustments
from . import rules
from . import tools
from . import vis

__all__ = ['Analysis']

ENCODING = 'utf-8'


log = logging.getLogger()


class Analysis:
    """Distibuted Morphology (DM) analyis from YAML configuration file."""

    Features = features.FeatureSystem

    Vis = vis.VocabularyItems

    Rules = rules.Rules

    Readjustments = readjustments.Readjustments

    Calculator = calculation.Calculator

    def __init__(self, filename, *, directory=None,
                 encoding: str = ENCODING) -> None:
        self.filename = filename
        self.results = tools.derive_filename(filename,
                                             suffix='-results',
                                             extension='yaml',
                                             directory=directory)

        log.info('%r', self)

        with open(self.filename, encoding=encoding) as f:
            cfg = yaml.safe_load(f)

        self.author = cfg.get('author', 'Anomymous')
        self.title = cfg.get('title', 'DM-Analyis')

        self.features = self.Features(cfg['features'],
                                      always_bag=cfg.get('multisets'))

        self.vis = self.Vis(cfg['vis'])

        self.rules = self.Rules(cfg.get('rules', []))

        self.readjustments = self.Readjustments(cfg.get('readjustments', []))

        self.paradigms = [collections.OrderedDict([
            ('name', p['name']),
            ('headers', collection_types.FlowList(p['headers'])),
            ('inputs', list(map(collection_types.FlowList, p['inputs']))),
            ('spellouts_expected', collection_types.List(p.get('spellouts_expected', []))),
        ]) for p in cfg['paradigms']]

        inputs = (i for p in self.paradigms for i in p['inputs'])
        self.inputs = list(map(SlotList.from_heads, inputs))

        self.calculator = self.Calculator(cfg.get('insertion', 'cyclic'),
                                          self.inputs, self.rules, self.vis,
                                          self.readjustments)

    def __repr__(self) -> str:
        return f'{self.__class__.__name__}({self.filename!r})'

    def calculate(self) -> None:
        log.info('\tcalculate..')
        (self.worklog, self.outputs, self.spellouts) = self.calculator()

    def save(self, *, encoding: str = ENCODING, newline: str = '') -> None:
        log.info('\tsave to %r..', self.results)

        data = collections.OrderedDict([
            ('author', self.author),
            ('title', self.title),
            ('insertion', self.calculator.insertion.kind),
            ('multisets', self.features.always_bag),
            ('features', self.features),
            ('vis', self.vis),
            ('rules', self.rules),
            ('readjustments', self.readjustments),
            ('paradigms', self.paradigms),
            ('worklog', self.worklog),
        ])

        with open(self.results, mode='w',
                  encoding=encoding, newline=newline) as f:
            yaml.dump(data, f)


class SlotList(collection_types.FlowList):
    """Hierarchy of potentially fused heads represented as sequence."""

    @classmethod
    def from_heads(cls, heads) -> Self:
        return cls(Slot([Head(h)]) for h in heads)

    def __str__(self) -> str:
        return ' '.join(map(str, self))


class Slot(collection_types.List):
    """Sequence of heads that have been fused."""

    def __str__(self) -> str:
        heads = ' '.join(map(str, self))
        return f'#{heads}#'


class Head(features.FeatureSet):
    """Head (morpheme, lexical item) as a (multi)set of morphosyntactic features."""

    def __str__(self) -> str:
        return f'[{super().__str__()}]'
