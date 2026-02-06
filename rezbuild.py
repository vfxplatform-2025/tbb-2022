# -*- coding: utf-8 -*-
import os
import sys
import shutil
import subprocess

def run_cmd(cmd, cwd=None):
    print(f"[RUN] {cmd}")
    subprocess.run(cmd, cwd=cwd, shell=True, check=True)

def clean_dir(path):
    if os.path.isdir(path):
        print(f"🧹 Cleaning: {path} (preserving .rxt markers)")
        for item in os.listdir(path):
            if item.endswith(".rxt"):
                print(f"🔒 Preserving {item}")
                continue
            p = os.path.join(path, item)
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)

def copy_package_py(source_path, install_root):
    src = os.path.join(source_path, "package.py")
    dst = os.path.join(install_root, "package.py")
    if os.path.isfile(src):
        print(f"📄 Copying package.py → {dst}")
        shutil.copy(src, dst)

def build(source_path, build_path, install_path, targets):
    version    = os.environ.get("REZ_BUILD_PROJECT_VERSION", "2022.2.0")
    name       = os.environ.get("REZ_BUILD_PROJECT_NAME", "tbb")
    src_dir    = os.path.join(source_path, "source", f"oneTBB-{version}")

    # Clean build and install dirs
    clean_dir(build_path)
    if "install" in targets:
        install_root = f"/core/Linux/APPZ/packages/{name}/{version}"
        clean_dir(install_root)
    else:
        install_root = install_path

    os.makedirs(build_path, exist_ok=True)
    os.makedirs(install_root, exist_ok=True)

    # Configure & build
    cmake_cmd = (
        f"cmake {src_dir}"
        f" -DCMAKE_INSTALL_PREFIX={install_root}"
        " -DCMAKE_BUILD_TYPE=Release"
        " -DBUILD_SHARED_LIBS=ON"
        " -DCMAKE_POSITION_INDEPENDENT_CODE=ON"
        " -G Ninja"
    )
    run_cmd(cmake_cmd, cwd=build_path)
    run_cmd("ninja", cwd=build_path)

    # Install headers & libs
    if "install" in targets:
        run_cmd("ninja install", cwd=build_path)
        
        # Fix OneAPI header layout: copy include/oneapi/tbb → include/tbb
        oneapi_path = os.path.join(install_root, "include", "oneapi", "tbb")
        dest        = os.path.join(install_root, "include", "tbb")
        os.makedirs(dest, exist_ok=True)
        
        if os.path.isdir(oneapi_path):
            print(f"🔧 Copying OneAPI TBB headers from {oneapi_path} to {dest}")
            shutil.copytree(oneapi_path, dest, dirs_exist_ok=True)
        else:
            print(f"⚠️ Warning: expected TBB headers at {oneapi_path} not found")
            # 기본 헤더들만 복사
            basic_headers = ["version.h", "task_group.h", "enumerable_thread_specific.h", "cache_aligned_allocator.h"]
            src_include = os.path.join(install_root, "include")
            for header in basic_headers:
                src_header = os.path.join(src_include, "oneapi", "tbb", header)
                if os.path.isfile(src_header):
                    dst_header = os.path.join(dest, header)
                    shutil.copy2(src_header, dst_header)
                    print(f"📄 Copied {header}")

        # USD가 TBB 헤더를 확실히 찾을 수 있도록 심볼릭 링크도 생성
        oneapi_tbb_path = os.path.join(install_root, "include", "oneapi", "tbb")
        if os.path.isdir(oneapi_tbb_path):
            for header_file in os.listdir(oneapi_tbb_path):
                if header_file.endswith('.h'):
                    src_path = os.path.join(oneapi_tbb_path, header_file)
                    dst_path = os.path.join(dest, header_file)
                    if not os.path.exists(dst_path):
                        try:
                            os.symlink(src_path, dst_path)
                            print(f"🔗 Created symlink for {header_file}")
                        except OSError:
                            # 심볼릭 링크 실패시 복사
                            shutil.copy2(src_path, dst_path)
                            print(f"📄 Copied {header_file} (symlink failed)")

        # Create legacy stub header for tbb_stddef.h to satisfy FindTBB
        stub_header = os.path.join(dest, "tbb_stddef.h")
        print(f"🛠 Creating legacy header stub: {stub_header}")
        with open(stub_header, "w") as f:
            f.write("""\
#ifndef __TBB_tbb_stddef_H
#define __TBB_tbb_stddef_H
// Legacy compatibility header for oneTBB ≥2021
#include <oneapi/tbb/version.h>
#endif
""")

        # Create legacy stub header for tbb_thread.h (USD에서 필요)
        thread_header = os.path.join(dest, "tbb_thread.h")
        print(f"🛠 Creating legacy thread header stub: {thread_header}")
        with open(thread_header, "w") as f:
            f.write("""\
#ifndef __TBB_tbb_thread_H
#define __TBB_tbb_thread_H
// Legacy compatibility header for oneTBB ≥2021
// tbb_thread.h functionality is now in std::thread
#include <thread>
#include <oneapi/tbb/version.h>

namespace tbb {
    // Legacy tbb_thread class for backward compatibility
    class tbb_thread {
    private:
        std::thread thread_;
    public:
        template<typename Function, typename... Args>
        explicit tbb_thread(Function&& f, Args&&... args)
            : thread_(std::forward<Function>(f), std::forward<Args>(args)...) {}
        
        tbb_thread() = default;
        tbb_thread(const tbb_thread&) = delete;
        tbb_thread& operator=(const tbb_thread&) = delete;
        tbb_thread(tbb_thread&&) = default;
        tbb_thread& operator=(tbb_thread&&) = default;
        
        void join() { 
            if (thread_.joinable()) thread_.join(); 
        }
        
        void detach() { 
            thread_.detach(); 
        }
        
        bool joinable() const { 
            return thread_.joinable(); 
        }
        
        std::thread::id get_id() const { 
            return thread_.get_id(); 
        }
        
        std::thread::native_handle_type native_handle() { 
            return thread_.native_handle(); 
        }
    };
    
    // Also provide the simple alias for compatibility
    using thread = std::thread;
}

#endif
""")

        # Create task_scheduler_init.h compatibility header
        task_scheduler_header = os.path.join(dest, "task_scheduler_init.h")
        print(f"🛠 Creating task_scheduler_init.h stub: {task_scheduler_header}")
        with open(task_scheduler_header, "w") as f:
            f.write("""\
#ifndef __TBB_task_scheduler_init_H
#define __TBB_task_scheduler_init_H
// Legacy compatibility header for oneTBB ≥2021
#include <oneapi/tbb/global_control.h>
#include <oneapi/tbb/version.h>

namespace tbb {
    // Legacy task_scheduler_init class
    class task_scheduler_init {
    private:
        std::unique_ptr<tbb::global_control> _control;
    public:
        static const int automatic = -1;
        static const int deferred = -2;
        
        task_scheduler_init() : _control(nullptr) {}
        
        explicit task_scheduler_init(int max_threads) {
            if (max_threads > 0) {
                _control = std::make_unique<tbb::global_control>(
                    tbb::global_control::max_allowed_parallelism, max_threads);
            }
        }
        
        ~task_scheduler_init() = default;
        
        void initialize(int max_threads = automatic) {
            if (max_threads > 0 && !_control) {
                _control = std::make_unique<tbb::global_control>(
                    tbb::global_control::max_allowed_parallelism, max_threads);
            }
        }
        
        void terminate() {
            _control.reset();
        }
        
        bool is_active() const {
            return _control != nullptr;
        }
        
        static int default_num_threads() {
            return tbb::global_control::active_value(
                tbb::global_control::max_allowed_parallelism);
        }
    };
}

#endif
""")

        # Create enumerable_thread_specific.h compatibility header  
        ets_header = os.path.join(dest, "enumerable_thread_specific.h")
        print(f"🛠 Creating enumerable_thread_specific.h compatibility: {ets_header}")
        with open(ets_header, "w") as f:
            f.write("""\
#ifndef __TBB_enumerable_thread_specific_H
#define __TBB_enumerable_thread_specific_H
// Legacy compatibility header for oneTBB ≥2021

// Force include oneAPI header with absolute path
#if __has_include(<oneapi/tbb/enumerable_thread_specific.h>)
    #include <oneapi/tbb/enumerable_thread_specific.h>
    #define ONEAPI_TBB_AVAILABLE 1
#else
    #define ONEAPI_TBB_AVAILABLE 0
    #warning "oneapi/tbb/enumerable_thread_specific.h not found"
#endif

#if ONEAPI_TBB_AVAILABLE
// Now we can safely use oneapi::tbb namespace
namespace tbb {
    // Main class template - use the full oneapi implementation
    template<typename T, typename Allocator = std::allocator<T>, typename ETS = oneapi::tbb::ets_key_per_instance>
    using enumerable_thread_specific = oneapi::tbb::enumerable_thread_specific<T, Allocator, ETS>;
    
    // Related types and constants
    using oneapi::tbb::flattened2d;
    using oneapi::tbb::ets_key_per_instance;
    using oneapi::tbb::ets_key_usage_type;
    using oneapi::tbb::ets_no_key;
    using oneapi::tbb::ets_suspend_aware;
    
    // Split type for compatibility
    using oneapi::tbb::split;
}
#else
// Fallback: create a minimal stub
namespace tbb {
    template<typename T>
    class enumerable_thread_specific {
    private:
        thread_local static T local_value;
    public:
        T& local() { return local_value; }
        const T& local() const { return local_value; }
    };
    
    template<typename T>
    thread_local T enumerable_thread_specific<T>::local_value{};
}
#endif

#endif
""")

        # Create atomic.h compatibility header
        atomic_header = os.path.join(dest, "atomic.h")
        print(f"🛠 Creating atomic.h compatibility: {atomic_header}")
        with open(atomic_header, "w") as f:
            f.write("""\
#ifndef __TBB_atomic_H
#define __TBB_atomic_H
// Legacy compatibility header for oneTBB ≥2021
#include <atomic>
#include <oneapi/tbb/version.h>

namespace tbb {
    // Legacy atomic wrapper
    template<typename T>
    class atomic {
    private:
        std::atomic<T> atom_;
    public:
        atomic() = default;
        atomic(T value) : atom_(value) {}
        
        T load() const { return atom_.load(); }
        void store(T value) { atom_.store(value); }
        
        T fetch_and_add(T value) { return atom_.fetch_add(value); }
        T fetch_and_sub(T value) { return atom_.fetch_sub(value); }
        
        bool compare_and_swap(T expected, T desired) {
            return atom_.compare_exchange_weak(expected, desired);
        }
        
        operator T() const { return atom_.load(); }
        T operator=(T value) { atom_.store(value); return value; }
        T operator++() { return atom_.fetch_add(1) + 1; }
        T operator++(int) { return atom_.fetch_add(1); }
        T operator--() { return atom_.fetch_sub(1) - 1; }
        T operator--(int) { return atom_.fetch_sub(1); }
    };
}

#endif
""")

        # Create task.h compatibility header with task classes
        task_header = os.path.join(dest, "task.h")
        print(f"🛠 Creating task.h compatibility: {task_header}")
        with open(task_header, "w") as f:
            f.write("""\
#ifndef __TBB_task_H
#define __TBB_task_H
// Legacy compatibility header for oneTBB ≥2021
#include <oneapi/tbb/task_group.h>
#include <oneapi/tbb/task_arena.h>
#include <memory>
#include <functional>

namespace tbb {
    // Legacy task class implementation
    class task {
    public:
        virtual ~task() = default;
        virtual task* execute() = 0;
        
        // Legacy methods - these are stubs for compatibility
        static task* allocate_root() { return nullptr; }
        task* allocate_continuation() { return nullptr; }
        task* allocate_child() { return nullptr; }
        task* allocate_additional_child_of(task&) { return nullptr; }
        void spawn(task&) {}
        void spawn_and_wait_for_all() {}
        void wait_for_all() {}
        void destroy() {}
        void recycle_as_continuation() {}
        void recycle_as_child_of() {}
        void set_ref_count(int) {}
        int ref_count() const { return 0; }
        int decrement_ref_count() { return 0; }
        int increment_ref_count() { return 0; }
        bool is_stolen_task() const { return false; }
        void note_affinity(int) {}
    };
    
    // Legacy empty_task
    class empty_task : public task {
    public:
        task* execute() override { return nullptr; }
    };
    
    // Legacy task_group_context
    class task_group_context {
    public:
        task_group_context() = default;
        void cancel_group_execution() {}
        bool is_group_execution_cancelled() const { return false; }
        void reset() {}
    };
    
    // Legacy task scheduler
    namespace internal {
        class task_scheduler_init {
        public:
            static const int automatic = -1;
            static const int deferred = -2;
            
            task_scheduler_init() = default;
            explicit task_scheduler_init(int) {}
            ~task_scheduler_init() = default;
            
            void initialize(int = automatic) {}
            void terminate() {}
            bool is_active() const { return true; }
            static int default_num_threads() { return std::thread::hardware_concurrency(); }
        };
    }
    
    using task_scheduler_init = internal::task_scheduler_init;
}

#endif
""")

        # Create tbb.h master header - USD가 이것을 include할 수 있도록
        tbb_master_header = os.path.join(dest, "tbb.h")
        print(f"🛠 Creating tbb.h master header: {tbb_master_header}")
        with open(tbb_master_header, "w") as f:
            f.write("""\
#ifndef __TBB_tbb_H
#define __TBB_tbb_H
// Master TBB header for oneTBB ≥2021 compatibility

// CRITICAL: Include actual oneAPI headers first
#include <oneapi/tbb/version.h>
#include <oneapi/tbb/task_group.h>
#include <oneapi/tbb/task_arena.h>
#include <oneapi/tbb/parallel_for.h>
#include <oneapi/tbb/parallel_reduce.h>
#include <oneapi/tbb/blocked_range.h>
#include <oneapi/tbb/global_control.h>
#include <oneapi/tbb/enumerable_thread_specific.h>
#include <oneapi/tbb/cache_aligned_allocator.h>

// Include our compatibility headers after oneAPI headers
#include "task_scheduler_init.h"
#include "tbb_thread.h"
#include "atomic.h"
#include "task.h"

// Legacy namespace compatibility - now safe to use oneapi::tbb
namespace tbb {
    // Re-export common types
    using oneapi::tbb::task_group;
    using oneapi::tbb::task_arena;
    using oneapi::tbb::parallel_for;
    using oneapi::tbb::parallel_reduce;
    using oneapi::tbb::blocked_range;
    using oneapi::tbb::split;
    using oneapi::tbb::global_control;
    
    // enumerable_thread_specific with template support
    template<typename T, typename Allocator = std::allocator<T>, typename ETS = oneapi::tbb::ets_key_per_instance>
    using enumerable_thread_specific = oneapi::tbb::enumerable_thread_specific<T, Allocator, ETS>;
    
    // cache_aligned_allocator
    template<typename T>
    using cache_aligned_allocator = oneapi::tbb::cache_aligned_allocator<T>;
}

#endif
""")

        # Create blocked_range.h compatibility header
        blocked_range_header = os.path.join(dest, "blocked_range.h")
        print(f"🛠 Creating blocked_range.h compatibility: {blocked_range_header}")
        with open(blocked_range_header, "w") as f:
            f.write("""\
#ifndef __TBB_blocked_range_H
#define __TBB_blocked_range_H
// Legacy compatibility header for oneTBB ≥2021

// Include actual oneAPI header first
#include <oneapi/tbb/blocked_range.h>

namespace tbb {
    using oneapi::tbb::blocked_range;
    using oneapi::tbb::split;
}

#endif
""")

        # Create parallel_for.h compatibility header
        parallel_for_header = os.path.join(dest, "parallel_for.h")
        print(f"🛠 Creating parallel_for.h compatibility: {parallel_for_header}")
        with open(parallel_for_header, "w") as f:
            f.write("""\
#ifndef __TBB_parallel_for_H
#define __TBB_parallel_for_H
// Legacy compatibility header for oneTBB ≥2021

// Include actual oneAPI headers first
#include <oneapi/tbb/parallel_for.h>
#include <oneapi/tbb/partitioner.h>

namespace tbb {
    using oneapi::tbb::parallel_for;
    using oneapi::tbb::auto_partitioner;
    using oneapi::tbb::simple_partitioner;
    using oneapi::tbb::affinity_partitioner;
    using oneapi::tbb::static_partitioner;
}

#endif
""")

        # Copy package.py into the install directory
        copy_package_py(source_path, install_root)
        print(f"✅ oneTBB {version} installed at {install_root}")

if __name__ == "__main__":
    build(
        source_path  = os.environ["REZ_BUILD_SOURCE_PATH"],
        build_path   = os.environ["REZ_BUILD_PATH"],
        install_path = os.environ["REZ_BUILD_INSTALL_PATH"],
        targets      = sys.argv[1:]
    )
