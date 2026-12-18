PR Report
=========

.. note::

  This report is designed for developers working on a pull request. It focuses on fast feedback about whether the pull request introduced test failures, rather than on Octoprobe itself.

.. note::

    | 🔴 ``error``: Infrastructure error; **not** relevant to the PR - may be ignored.
    | ❌ ``failed``: Test failed; **relevant** to the PR.


Terminology
^^^^^^^^^^^

.. list-table::
    :header-rows: 1
    :widths: 25 25 50

    * - Topic
      - Term
      - Comments
    * - Test outcome
      - ✅ ``passed``
      - One or more tests passed
    * - Test outcome
      - ✅† ``flaky``
      - Some tests passed and some failed
    * - Test outcome
      - ❌ ``failed``
      - All test executions failed
    * - Test outcome
      - ✅‡ ``xfailed``
      - Test failed or was flaky, but is known to fail.
    * - Test outcome
      - ↷ ``skipped``
      - Test was skipped
    * - Test run
      - 🔴 ``error``
      - Test could not execute; no outcome exists. For example, flashing failed


PR Report
----------------------------------

.. image:: images/report_pr.png
    :scale: 70%
    :align: center

Focus on the ❌ ``failed``: Has this PR introduced this error?

Click the ❌ in row ``ESP32_C3_DEVKIT``, column ``hardware``, to open the detail report below.

Detail Report
----------------------------------

.. image:: images/report_detail_table_ESP32_C3.png
    :scale: 70%
    :align: center

Above we see that ``extmod_hardware/machine_pwm.py`` failed. The test ran 3 times ❌❌❌ and the outcome was ❌. The outcome of ❌✅❌ would be ✅†``flaky``.

Filter
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Below is the filter that led to the result above: as only ``ESP32_C3_DEVKIT`` and ``failed`` are selected, the table shows a single row.

.. image:: images/report_detail_filter_ESP32_C3.png
    :scale: 70%
    :align: center

Below, all checkboxes are ticked and only the ``Testname`` filter ``uart_irq`` is active. The table now lists 21 rows.

.. image:: images/report_detail_filter_uart_irq.png
    :scale: 70%
    :align: center

|

.. note::

  Every checkbox label is followed by a triple, for example ``(21/7❌/0🔴)``:

  .. list-table::
      :header-rows: 1
      :widths: 20 80

      * - Position
        - Meaning
      * - ``all``
        - the number of test results (table rows) for this value, whatever the outcome
      * - ❌ ``failed``
        - how many of those have outcome ``failed``
      * - 🔴 ``error``
        - how many of those have outcome ``error``

.. note::

  The ``Copy Link`` button copies a link to this report that contains the current filter settings.
  Paste it into a PR review or an email: the recipient sees exactly the same filtered result.

Implementation
----------------------------------

.. mermaid::

   sequenceDiagram
       participant PR as Pull request
       participant GH as GitHub Action
       participant Runner as Self-hosted runner
       participant Reports as reports.octoprobe.org

       PR->>GH: Trigger test action
       GH->>Runner: Run mptest
       GH->>Reports: Upload reports
       GH-->>PR: Add PR report comment



* PR triggers action on https://github.com/octoprobe/testbed_micropython.
* A selfhosted runner runs currently in Wetzikon/Switzerland. It is calling `mptest xxx`.
* The resulting reports will be posted to https://reports.octoprobe.org/.
* The webserver just shows the directory structure which was created by running `mptest`. You may navigate in this structure to find all details about the testrun.