# Known Limits

An honest list of what the check does not catch, so nobody mistakes a green result for proof.

- **Cleverly hidden skips.** Skip patterns are a tripwire. An aliased skip, or a marker in an unusual form, can get through. Extend `skip_patterns` for your language.
- **Test config.** A change to `pytest.ini`, `conftest.py` or similar can deselect tests with no change to a test file. Protect those files with code owners.
- **Weak tests from the start.** The check only sees changes. A new test that asserts nothing passes. That is why you break each feature on purpose, and repeat that on a schedule.
- **Dependencies between features.** A change to one feature can break another that does not list that file. Run every proof on a schedule.
- **Outside `mapped_paths`.** Dependency files, CI, feature flags, cloud settings and third-party APIs are invisible to it.
- **Untracked test files.** With `--worktree`, a skip marker in a new untracked test is not read. CI sees it after commit.
- **Timeouts.** A proof's child process can outlive the script's timeout, so set a job timeout in CI.
- **The check script itself.** A change can edit it, which is why CI runs the base branch's copy, and code owners protect it.
- **A new test file that reaches into an old one.** A new test file passes. The check looks in it only for skip markers, so it can still switch an existing test off. If a proof discovers a whole folder, a new file there can import an existing test and replace it. Even when a proof names one test module, a new file that the language loads first, such as a Python `__init__.py` in the test folder, can patch the test library before the test runs. Either way the proof passes with the feature broken. The check prints a note naming each new test file. Read those files.
- **Local runs on a tree git is not showing in full.** Without `--worktree`, an uncommitted edit to a test file is not checked, but the proof still runs against it. With `--worktree`, a test file marked `assume-unchanged` or `skip-worktree` in the local index is hidden from the check in the same way. Neither reaches CI, which checks out a clean copy, so treat CI as the gate and a local pass as a first look.
- **Noise.** Any line changed, removed or added in an existing test file needs a person, blank lines included, so a new test in an existing file does too. So does a change to a binary test file or to a test file's mode. That is deliberate, and it costs reviewer time. A new test in a new file passes, and so does removing a line that is only a skip marker.
