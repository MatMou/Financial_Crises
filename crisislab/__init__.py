"""crisislab: the Python toolkit of the course *Economic and Financial Crises*.

Plain functions grouped by topic:

data       downloads and caches the datasets used in the sessions
filters    Hodrick-Prescott trends, one-sided credit gaps, the Basel buffer guide
ews        early-warning targets, signals approach, ROC/AUROC, logit models
lp         business-cycle peaks, event paths, panel local projections
models     Diamond-Dybvig, global games, Flood-Garber, debt dynamics,
           Eisenberg-Noe contagion, a stablecoin run
bubbles    Phillips-Shi-Yu BSADF/GSADF bubble tests
systemic   MES, SRISK, Delta-CoVaR
plotting   figure style and helpers
"""

from . import bubbles, data, ews, filters, lp, models, plotting, systemic  # noqa: F401

__version__ = "1.0.0"
