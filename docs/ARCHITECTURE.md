# NSS-EC-FINAL architecture

## Goal
Keep files in three clouds so that
1. no single cloud can read anything,
2. any two clouds, or all three, cannot read anything either, because only the owner can finish the key derivation (sovereignty),
3. one cloud failing does not stop reads (availability),
4. the owner key itself has no single point of failure.

## Notation
| Symbol | Meaning |
|---|---|
| M | master key, 32 random bytes per file, split with Shamir 2-of-3 across the clouds |
| K | owner key, created once, stored in the owner's HSM (SoftHSM2 in the simulation), never leaves it |
| K' | owner tag, HMAC-SHA256(K, owner-tag prefix + file_id), 32 bytes, computed inside the HSM |
| R | root key, HKDF(M, salt = K') |
| kᵢ | AES-256 key of shard i, HKDF(R, shard label + i) |

## Layers
| Layer | Content | Status |
|---|---|---|
| `core/` | constants, Shamir, Reed-Solomon, AES-256-GCM, HKDF, key schedule, object layout, encode and decode | frozen |
| `owner/` | owner key providers (PKCS#11 and software), key ceremony, custodian backup | may change |
| `services/` | erasure, encryption, key, sharing, integrity, placement, connector services and the orchestrator | may change |

## Write path
![write path](figures/write_path.png)

1. The key service creates M and asks the HSM for K'. It derives R and the nine shard keys.
2. The erasure service pads the file and makes 9 shards, RS(9,6).
3. The encryption service seals each shard with AES-256-GCM. The associated data holds the file id and the shard index, so a shard cannot be moved to another position or file.
4. The sharing service splits M with Shamir 2-of-3.
5. The integrity service computes a keyed tag of the file. The clouds never see a plain hash of the file.
6. The placement service assigns cloud 0 shards 0 to 2, cloud 1 shards 3 to 5, cloud 2 shards 6 to 8, and one share to each cloud.
7. The connector uploads 12 objects: 9 shards and 3 shares.

## Read path
![read path](figures/read_path.png)

Two shares give M, the HSM gives K', R and the keys follow, six shards decrypt, Reed-Solomon rebuilds the file, and the integrity tag is checked.

## Objects at a cloud
| Object | Content |
|---|---|
| `{file_id}/shard_{i}` | 12-byte nonce, ciphertext and 16-byte tag of shard i |
| `{file_id}/share_{j}` | JSON with the Shamir share (x, y), the padding length and the keyed integrity tag |

There are no key bundles. Keys are never stored. They are derived from M and K' each time.

## Services
![services](figures/services.png)

The services talk over a small local bus (`services/bus.py`): a JSON header and a binary payload, over localhost HTTP, or in-process for tests. The key service is the only one that talks to the HSM, and it never returns K.

## Protection of the owner key
![key protection](figures/key_protection.png)

`python -m owner.ceremony create config/owner.json` creates K, loads it into the primary and standby tokens as a non-extractable key, writes 5 custodian share files (any 3 restore K) and drops K. `restore` rebuilds K from 3 shares into a new token.

## Failure and attack matrix
| Situation | Result |
|---|---|
| One cloud down | reads work (6 shards, 2 shares) |
| Two clouds down | reads fail |
| One cloud reads its own data | nothing, 3 shards and 1 share |
| Two or three clouds collude | M is rebuilt but K' is missing, nothing decrypts |
| HSM unavailable | reads and writes fail until the standby is used |
| Primary and standby HSM lost | restore K from 3 of 5 custodians |
| K destroyed on purpose | every file is unreadable (crypto-shredding) |
| Shard edited or swapped | AES-GCM authentication fails |

## Limits
- SoftHSM2 keeps keys in software. The PKCS#11 interface is the same as a real HSM, so production changes only the library path and the PIN.
- During the ceremony K is in memory. A real HSM would back up with its own wrap and unwrap.
- M is in the memory of the key service and the orchestrator while a file is written or read.
- Files are handled whole in memory. Large files need chunking, which is not in this version.
- The three clouds tolerate exactly one failure.
