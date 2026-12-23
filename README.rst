Testbed `testbed_micropython`
=============================

`Documentation <http://www.octoprobe.org/testbed_micropython>`_


* `README_manual_tests.md <README_manual_tests.md>`_

Install `testbed_micropython`
-----------------------------

.. code-block:: bash

   cd ~/work_octoprobe/testbed_micropython

   uv venv --python 3.13
   source .venv/bin/activate

   uv pip install -e .[dev,doc,mcp]
   # Optional: Use the local folder instead of the version from github
   uv pip install -e ../octoprobe

Update `octoprobe` and `git_cached_repo`
----------------------------------------

.. code-block:: bash

   cd ~/work_octoprobe/testbed_micropython
   source .venv/bin/activate

   uv pip install --upgrade-package octoprobe --upgrade-package git-cached-repo -e .
   rm -rf .mypy_cache
   # The command above switches back to the version from github: Use the local folder again
   uv pip install -e ../octoprobe
