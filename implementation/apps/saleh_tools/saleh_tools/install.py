from saleh_platform_core.install import seed_utility_requirements


def seed():
    """Idempotently create the 211 utility requirement records, all disabled."""
    return seed_utility_requirements()
