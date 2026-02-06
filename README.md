# tbb 2022.2.0 (Major v2022)

VFX Platform 2025 compatible build package for tbb.

## Package Information

- **Package Name**: tbb
- **Version**: 2022.2.0
- **Major Version**: 2022
- **Repository**: vfxplatform-2025/tbb-2022
- **Description**: Intel oneTBB (Threading Building Blocks)

## Build Instructions

```bash
rez-build -i
```

## Package Structure

```
tbb/
├── 2022.2.0/
│   ├── package.py      # Rez package configuration
│   ├── rezbuild.py     # Build script
│   ├── get_source.sh   # Source download script (if applicable)
│   └── README.md       # This file
```

## Installation

When built with `install` target, installs to: `/core/Linux/APPZ/packages/tbb/2022.2.0`

## Version Strategy

This repository contains **Major Version 2022** of tbb. Different major versions are maintained in separate repositories:

- Major v2022: `vfxplatform-2025/tbb-2022`

## VFX Platform 2025

This package is part of the VFX Platform 2025 initiative, ensuring compatibility across the VFX industry standard software stack.
