"""
Master Test Runner for 20-Day Roadmap Verification
Executes all unit and integration test suites and displays a formatted report.
"""
import unittest
import sys
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from tests.test_simulator import TestSimulatorAndValidation
from tests.test_canonical_hash import TestCanonicalHashing
from tests.test_repository import TestRepository
from tests.test_blockchain import TestBlockchainIntegration
from tests.test_web_routes import TestWebRoutes

def run_all():
    print("=" * 70)
    print("  PHARMAGUARD TEST SUITE: 20-DAY ROADMAP VERIFICATION")
    print("=" * 70)

    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    suite.addTests(loader.loadTestsFromTestCase(TestSimulatorAndValidation))
    suite.addTests(loader.loadTestsFromTestCase(TestCanonicalHashing))
    suite.addTests(loader.loadTestsFromTestCase(TestRepository))
    suite.addTests(loader.loadTestsFromTestCase(TestBlockchainIntegration))
    suite.addTests(loader.loadTestsFromTestCase(TestWebRoutes))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    print("\n" + "=" * 70)
    print("  TEST SUMMARY")
    print("=" * 70)
    print(f"  * Total Tests Run: {result.testsRun}")
    print(f"  * Passed:          {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"  * Failures:        {len(result.failures)}")
    print(f"  * Errors:          {len(result.errors)}")
    print("=" * 70)

    if result.wasSuccessful():
        print("  >>> ALL TEST VERIFICATIONS PASSED (100% SUCCESS) <<<")
        return 0
    else:
        print("  >>> SOME TESTS FAILED <<<")
        return 1

if __name__ == "__main__":
    sys.exit(run_all())
