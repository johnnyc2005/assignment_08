"""
classify.py — why did each visit happen?  **You design this one.**

Every visit gets one of the five reasons in settings.REASONS:

    on the way to work   stopped on the trip from home to work
    during work          a break from work, near work
    on the way home      stopped on the trip from work to home
    near home            near where they live (weekends, mornings off, evenings)
    other                none of these: an event, shopping, visiting a friend

Nobody told us the reasons. You decide which features matter and where the
cut-offs go, then check your rules against the survey with the scorer
(`python code/check_score.py`). Look at your results on the charts, too: if
"on the way to work" visits show up at 2 p.m., your rules are off.

The rules use the clock (weekday, hour) to say what part of the day it is, and
the place (d_home, d_work, detour, has_work) to say whether the shop fits that
part of the day. A visit that fits no workday pattern is "near home" when the
shop is close to home, and "other" when it is close to nothing.
"""

import numpy as np
import pandas as pd

from .settings import (
    DURING_WORK,
    NEAR_HOME,
    ON_THE_WAY_HOME,
    ON_THE_WAY_TO_WORK,
    OTHER,
)

# --- time cut-offs (hour of day) ---
WORK_STARTS_BY = 10.0     # weekday visits before this can be the commute in
WORK_ENDS_BY = 15.5       # weekday visits before this can be during work
EVENING_ENDS_BY = 19.5    # weekday visits before this can be the commute home

# --- place cut-offs (km) ---
NEAR_HOME_KM = 2.0        # shop this close to home counts as "near home"
NEAR_WORK_KM = 1.0        # shop this close to work counts as "near work"
DETOUR_KM = 2.0           # shop adding less than this to the commute is "on the way"


def classify_visits(visits: pd.DataFrame) -> pd.DataFrame:
    """`visits` (from add_features) with a new `reason` column: one of the five
    reasons in settings.REASONS for every row.

    A new DataFrame, same rows in the same order; `visits` is not changed.

    Rules, checked in order (the first one that is true wins):

    1. a working member, weekday morning, shop on the commute -> on the way to work
    2. a working member, weekday midday, shop near work       -> during work
    3. a working member, weekday late afternoon, on the commute -> on the way home
    4. shop near home (weekends, no Work, mornings off, evenings) -> near home
    5. anything else (far from home, work and the commute)      -> other

    Members with no Work have NaN for d_work and detour, so rules 1-3 can
    never be true for them: nothing is "on the way to work" without a job.
    """
    result = visits.copy()
    hour = result["hour"]

    workday = result["weekday"] & result["has_work"]
    morning = hour < WORK_STARTS_BY
    midday = (hour >= WORK_STARTS_BY) & (hour < WORK_ENDS_BY)
    late_afternoon = (hour >= WORK_ENDS_BY) & (hour < EVENING_ENDS_BY)

    close_to_home = result["d_home"] <= NEAR_HOME_KM
    close_to_work = result["d_work"] <= NEAR_WORK_KM
    on_the_way = result["detour"] <= DETOUR_KM

    result["reason"] = np.select(
        [
            workday & morning & on_the_way,
            workday & midday & close_to_work,
            workday & late_afternoon & on_the_way,
            close_to_home,
        ],
        [ON_THE_WAY_TO_WORK, DURING_WORK, ON_THE_WAY_HOME, NEAR_HOME],
        default=OTHER,
    )
    return result
