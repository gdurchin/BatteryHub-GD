#pragma once
// GD uses an isolated release job and a main-only GitHub environment for ECDSA signing.
// The installed client trusts the pinned public key, not an unauthenticated checksum.
// Signature: ECDSA P-256 over SHA-256 of the file's bytes, 64 bytes r || s, base64 in the .sig file.
#include <cstddef>
#include <string>

namespace updates {
constexpr std::size_t MaxSumsBytes = 64 * 1024;
constexpr std::size_t MaxSignatureBytes = 1024;

// keyBase64: a BCRYPT_ECCPUBLIC_BLOB (ECS1, 32-byte X and Y), base64.
bool VerifySignature(const std::string& data, const std::string& signatureText, const std::string& keyBase64);
// Tries every key in update_public_key.h. False when none is configured.
bool VerifyReleaseSignature(const std::string& data, const std::string& signatureText);
bool ReleaseKeyConfigured();
// The lowercase hex SHA-256 listed for fileName in a sha256sum-style list ("<hex>  <name>" or
// "<hex> *<name>" per line). False unless exactly one well-formed line names it.
bool SignedHash(const std::string& sums, const std::string& fileName, std::string& hex);
bool Base64Decode(const std::string& text, std::string& out);
}
