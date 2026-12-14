from setuptools import setup, find_packages

setup(
    name="buildly",
    version="4.0.0",
    packages=find_packages(),
    install_requires=[
        "click>=8.0",
        "requests>=2.28",
        "PyYAML>=6.0",
        "rich>=13.0",
    ],
    entry_points={
        "console_scripts": [
            "buildly=buildly.cli:cli",
        ],
    },
    python_requires=">=3.9",
)
