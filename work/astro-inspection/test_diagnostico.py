import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import diagnostico as diag


class DiagnosticoTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.run_dir = self.root / "testes" / ("1" * 32)
        self.run_dir.mkdir(parents=True)
        self.card = self.root / "ASTRODIAG"
        self.record = self.card / self.run_dir.name
        self.record.mkdir(parents=True)
        (self.record / "run-id.txt").write_text(self.run_dir.name)

    def test_collect_after_recovery_without_usb(self):
        (self.record / "status.txt").write_text("GDB finished (0)")
        (self.record / "gdb.txt").write_text(
            "Program received signal SIGSEGV\n#0  example ()\n#1  caller ()\n" + "extra\n" * 5000)
        result = diag.collect(self.run_dir, card=self.card)
        self.assertEqual(len(result.splitlines()), 3)
        self.assertEqual((self.run_dir / "gdb.txt").read_bytes(), (self.record / "gdb.txt").read_bytes())

    def test_incomplete_and_stale_records(self):
        (self.record / "status.txt").write_text("GDB starting")
        self.assertIn("Sem pilha", diag.collect(self.run_dir, card=self.card))
        (self.record / "run-id.txt").write_text("0" * 32)
        with self.assertRaises(ValueError):
            diag.collect(self.run_dir, card=self.card)

    def test_slot_guard(self):
        fastboot_calls = []

        def cmd(tool, *args, **kwargs):
            if tool == "adb":
                if "get-serialno" in args:
                    return "TEST"
                shell = args[-1]
                replies = {"getprop ro.boot.hardware.sku": "XT2073-2",
                           "getprop ro.product.device": "astro", "getprop sys.boot_completed": "1",
                           "getprop ro.boot.slot_suffix": "_b"}
                if shell.startswith("for f in "):
                    return "/storage/0000-1111/ASTRODIAG/request.txt"
                if shell.startswith("cat "):
                    return self.run_dir.name
                if shell.startswith("sha256sum"):
                    return diag.KIT_HASH + "  stack.tar"
                return replies.get(shell, "")
            fastboot_calls.append(args)
            if args == ("devices",):
                return "TEST fastboot"
            if "getvar" in args:
                values = {"product": "astro", "current-slot": "b", "securestate": "flashing_unlocked",
                          "slot-successful:b": "no"}
                return args[-1] + ": " + values[args[-1]]
            return ""

        with patch.object(diag, "command", side_effect=cmd), patch.object(diag, "check_files"), \
                patch.object(diag.subprocess, "check_output", return_value="sample.img"):
            with self.assertRaisesRegex(ValueError, "slot-successful"):
                diag.run_trial(self.run_dir)
        self.assertFalse(any("boot" in args for args in fastboot_calls))
        self.assertIn(("-s", "TEST", "reboot"), fastboot_calls)


if __name__ == "__main__":
    unittest.main()
