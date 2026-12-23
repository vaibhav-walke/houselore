"""Shared test setup."""

import pytest


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(recorder_mock, enable_custom_integrations):
    """Load custom_components/houselore, with a recorder so logbook can run."""
    yield
