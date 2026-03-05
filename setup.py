from setuptools import setup, find_packages

setup(
    name="it-automation-toolkit",
    version="1.0.0",
    author="Kevin Sammy",
    author_email="kmwendwa@bu.edu",
    description="A modular CLI toolkit for IT infrastructure monitoring, incident logging, and system health reporting.",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    url="https://github.com/kevin-sammy/it-automation-toolkit",
    packages=find_packages(),
    install_requires=[
        "psutil>=5.9.0",
        "pyyaml>=6.0",
    ],
    entry_points={
        "console_scripts": [
            "it-toolkit=main:main",
        ]
    },
    python_requires=">=3.8",
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Topic :: System :: Monitoring",
        "Topic :: System :: Networking :: Monitoring",
    ],
)
