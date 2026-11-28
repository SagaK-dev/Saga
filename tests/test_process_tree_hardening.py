from __future__ import annotations

import os
import sys
import unittest

from saga.native import NativeFailure
from saga.stdlib.modules import _bounded_process_output


@unittest.skipUnless(os.name == "posix", "POSIX process-group regression")
class ProcessTreeTests(unittest.TestCase):
    def test_descendant_holding_pipe_does_not_return_partial_success(self):
        command = (
            "import subprocess,sys; "
            "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'])"
        )
        with self.assertRaisesRegex(NativeFailure, "出力パイプ"):
            _bounded_process_output(sys.executable, ("-c", command), 5)

    def test_normal_output(self):
        code, out, err = _bounded_process_output(
            sys.executable, ("-c", "print('ok')"), 5
        )
        self.assertEqual((code, out.strip(), err), (0, b"ok", b""))
