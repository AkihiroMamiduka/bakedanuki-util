#pragma once

#include <cstring>
#include <shared_mutex>
#include <windows.h>

namespace cubeResearch::frameProgress {

struct Counters {
    char signature[8];
    LONG values[6];
};
static_assert(sizeof(Counters) == 32);

// Windows が保持するファイルマッピングへ集計する。描画中の各個体からはファイル I/O しない。
class File final {
public:
    ~File() { close(); }
    bool open(const wchar_t* path) {
        const HANDLE file = CreateFileW(path, GENERIC_READ | GENERIC_WRITE,
            FILE_SHARE_READ | FILE_SHARE_WRITE, nullptr, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, nullptr);
        if (file == INVALID_HANDLE_VALUE) return false;
        const HANDLE map = CreateFileMappingW(file, nullptr, PAGE_READWRITE, 0, sizeof(Counters), nullptr);
        CloseHandle(file);
        if (!map) return false;
        counters_ = static_cast<Counters*>(MapViewOfFile(map, FILE_MAP_WRITE, 0, 0, sizeof(Counters)));
        CloseHandle(map);
        if (!counters_) return false;
        // 新規ファイルだけを使い、カウンタの初期化後に形式を示す署名を公開する。
        std::memset(counters_->values, 0, sizeof(counters_->values));
        std::memcpy(counters_->signature, "BDCP0001", 8);
        return true;
    }
    void add(int index) const {
        if (counters_) InterlockedIncrement(&counters_->values[index]);
    }
    bool close() {
        if (!counters_) return true;
        const bool flushed = FlushViewOfFile(counters_, sizeof(Counters)) != 0;
        UnmapViewOfFile(counters_);
        counters_ = nullptr;
        return flushed;
    }
private:
    Counters* counters_ = nullptr;
};

inline std::shared_mutex gate;
inline File file;
}
