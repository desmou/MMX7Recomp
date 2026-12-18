#pragma once
#include <windows.h>
#include <filesystem>
#include <string>

namespace bundle {
std::filesystem::path executable();
std::wstring quote(const std::wstring& argument);
// An empty mode opens the location dialog. Cancelling returns an empty path.
std::filesystem::path install(const std::wstring& mode = {}, const std::filesystem::path& folder = {});
void open_launcher(const std::filesystem::path& exe, const std::filesystem::path& disc = {});
// Where a Standard installation is registered in the Windows account. MMX7_TEST_ACCOUNT, a folder, moves the
// registration, the Start menu shortcut and the account's saves aside, so tests never touch the player's own.
std::filesystem::path test_account();
std::wstring registry_key();
}
