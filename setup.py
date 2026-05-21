from setuptools import setup, find_packages

setup(
    name="stock-api-python",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "requests",
    ],
    entry_points={
        "console_scripts": [
            "stock-api=stock_api.cli:main",
        ],
    },
)
