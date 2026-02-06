# -*- coding: utf-8 -*-
name = "tbb"
version = "2022.2.0"
authors = ["Intel"]
description = "Intel oneTBB (Threading Building Blocks)"

build_requires = [
    "cmake-3.26.5",
    "gcc-11.5"
]

build_command = "python {root}/rezbuild.py {install}"

def commands():
    env.TBB_ROOT = "{root}"
    env.LD_LIBRARY_PATH.prepend("{root}/lib64")
    env.PKG_CONFIG_PATH.prepend("{root}/lib64/pkgconfig")    
    env.LIBRARY_PATH.prepend("{root}/lib64")
    env.CPATH.prepend("{root}/include")

