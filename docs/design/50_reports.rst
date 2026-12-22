Design: Reports
=============================

Outcomes
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^


Test Outcome: passed/failed/skipped
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. list-table::
    :header-rows: 1

    * - Topic
      - Term
      - Icon
      - Comments
    * - Test outcome
      - passed
      - ✅
      - One or more tests passed.
    * - Test outcome
      - flaky
      - ✅†
      - Some tests passed, others failed.
    * - Test outcome
      - failed
      - ❌
      - All tests failed.
    * - Test outcome
      - xfailed
      - ✅‡
      - Failed. But this is accepted.
    * - Test outcome
      - skipped
      - ↷
      - Skipped.
    * - Test run
      - success
      - 🔵
      - The test could be executed successfuly. The test outcome is valid. This is never displayed as passed/failed/skipped applies.
    * - Test run
      - error
      - 🔴
      - Test test could not be executed. For example the flashing failed. There is NO test outcome.


Merged Outcome: flaky
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
If there are multiple testruns for one test, this rule applies.

If any outcome is xfailed, this becomes merged outcome: an xfailed test is never flaky.
If all outcomes equal, this becomes merged outcome.
else: flaky.

Examples:

.. list-table::
    :header-rows: 1

    * - Outcomes
      - Merged Outcome
      - Comment
    * - ✅,✅,✅
      - ✅
      - All Outcomes equal
    * - ❌,❌,❌
      - ❌
      - All Outcomes equal
    * - ✅,❌,✅
      - ✅†
      - Flaky
    * - ✅,✅‡,✅
      - ✅‡
      - xfailed, never flaky

Aggregate Outcome
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

When testresults of many different tests and testresults are aggregated, this rule applies:

The aggregated outcome is the worst of all outcomes.
From best to worst: ↷, ✅, ✅‡, ✅†, ❌, 🔴

Examples:

.. list-table::
    :header-rows: 1

    * - Outcomes
      - Aggregate Outcome
      - Comment
    * - ✅,✅,✅
      - ✅
      - Worst outcome
    * - ✅,✅‡,✅
      - ✅‡
      - Worst outcome
    * - ✅,✅†,✅
      - ✅†
      - Worst outcome
    * - ✅,❌,✅
      - ❌
      - Worst outcome
    * - ❌,❌,❌
      - ❌
      - Worst outcome
    * - ✅,❌,🔴
      - 🔴
      - Worst outcome
    * - 🔴,🔴,🔴
      - 🔴
      - Worst outcome


Octoprobe Detail Report
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^


Filter: the (all/failed/error) tuple
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

In the "Filter" table, every checkbox label is followed by three numbers, for example:

.. code-block:: text

    esp32 (1099/3❌/1🔴)

The failed and error counts carry the outcome icon from the data (``outcome_icon.icon``).

The numbers count the test results (rows) for this value:

.. list-table::
    :header-rows: 1

    * - Position
      - Meaning
      - Example
    * - all
      - number of results with this value, whatever the outcome
      - 1099 results for ``esp32``
    * - failed
      - how many of those have outcome ``failed``
      - 3 of them failed
    * - error
      - how many of those have outcome ``error``
      - 1 of them is an error

``passed`` and ``skipped`` are not shown separately: they are part of ``all``.

The counts take the selection in the *other* filter rows into account, but not the
selection in the value's own row. So a tuple is the share this value contributes:

* The tuples of the ticked boxes in one row add up to the total shown next to "Reset filter".
* Unticking a box removes exactly its tuple from the total; ticking an unticked box adds exactly its tuple.
* A box contributing nothing is greyed out and shows ``(0/0/0)``.

Filter: url parameters
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The filters may be preset by url parameters, for example:

.. code-block:: text

    ?outcome=failed,flaky&mcu=esp32

.. list-table::
    :header-rows: 1

    * - Parameter
      - Filter
    * - ``fut``
      - FUT
    * - ``testgroup``
      - Testgroup
    * - ``mcu``
      - MCU
    * - ``tentacle``
      - Tentacle
    * - ``outcome``
      - Outcome

* For a given parameter, only the listed values are checked, all others unchecked.
* Filters without parameter are all checked.
* Values are comma separated and must match exactly (case sensitive).
