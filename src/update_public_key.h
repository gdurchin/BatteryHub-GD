#pragma once
// Public keys allowed to sign releases (see update_signature.h). Written by
// scripts/new-release-key.ps1; the matching private key stays on the maintainer's PC.
// More than one key lets a new key be added before an old one is retired.
// Empty means no key yet: official builds then refuse to compile, and updates cannot be installed.
namespace updates {
inline constexpr const char* ReleaseKeys[] = {
    "RUNTMSAAAADlTtoRKRLzU+x3HxnyLSWDdZUmygd2/vEcZ7vwIRFmGzUAhp/mXA0+G2lqxMJ0AJG5bb1StFUJZL3/4S4EUPXf",
};
}
