# ABL signing-envelope comparison

Evidence date: November 18, 2026. Scope: offline cryptographic and container-integrity comparison of two saved T-Mobile ABL images and one saved Global Android 11 ABL image. No phone command was issued, and no image was written or staged for automatic flashing.

## Result

All three saved images have internally valid three-certificate chains, matching signed load-segment hashes, and a valid ECDSA signature over the Qualcomm MBN header, OEM metadata, and hash table using SHA-384. They share the same self-signed root certificate fingerprint and the same first interpreted signing-metadata fields.

These checks establish internal signed-container integrity for the saved bytes. They do not establish that a particular device will accept or execute an image.

| Saved image | SHA-256 | ECDSA DER bytes | Zero padding |
| --- | --- | ---: | ---: |
| T-Mobile A | `8dc980ac3eef2002579e9a28a27342877e7e6ad95d7d928731e250345c64a029` | 102 | 2 |
| T-Mobile B | `1ca8a9ef5cd629ba24938618c43ca3517727831a7eecdccf9ea0f5f5493188d1` | 103 | 1 |
| Global Android 11 | `bbc3124efc93d6e1ed9e88a66aaa3fc993de0d5d1d1ed2427bf45c630dec0d06` | 103 | 1 |

## Certificate-chain checks

For every image, the leaf certificate validates under the intermediate, the intermediate validates under the root, and the root self-signature validates. The shared root certificate SHA-384 is:

`a26bc25799770106f32c2856606a87ad9c1e997d25b5e80ff30b0e47e4c85e1510d65d26540e3faf0a01f65c1e115652`

Shared root identity and valid certificate signatures are not proof of the device's fused trust configuration, certificate revocation state, or rollback policy.

## Signed-container checks

The only passing candidate signature form for all three images was `header_metadata_hash_table_sha384`: the ECDSA signature covers the Qualcomm MBN header, OEM metadata, and segment-hash table with SHA-384. Tested SHA-256 and SHA-512 variants and shorter candidate message forms did not validate.

The non-hash load segments match their stored SHA-384 digests:

| Image | Segment 0 bytes | Segment 0 result | Code segment bytes | Code segment result |
| --- | ---: | --- | ---: | --- |
| T-Mobile A | 148 | Match | 204,800 | Match |
| T-Mobile B | 148 | Match | 204,800 | Match |
| Global Android 11 | 148 | Match | 2,170,880 | Match |

The hash-table segment has a stored all-zero digest in each image and is intentionally not treated as a self-hash match.

## Signing metadata

The complete retained OEM metadata word arrays are byte-identical across the three images. The first interpreted fields are:

| Field | Value |
| --- | ---: |
| Major | 0 |
| Minor | 0 |
| Software ID | 28 |
| Hardware ID | 0 |
| OEM ID | 81 |
| Model ID | 19815 |
| App ID | 0 |

These labels describe the offline parser's interpretation of the first words. They are not device fuse readings.

## Evidence records

The retained detailed verification record is `analysis/windows-20261118/saved-abl-envelope-verification.json`, 9,460 bytes, SHA-256 `73014c8b991092db23d72f8b5f538b7b39ad8d80053377c8cfa2e45d08aaff30`.

The verifier source is retained offline as `analysis/windows-20261118/verify_saved_abl_envelopes.py`, SHA-256 `440bab71c5a98cef6310c8d620aeb4575614df5250a4c02400f2326da913a16f`. It depends on private binary inputs and an earlier local helper, so it is indexed rather than published as a portable repository tool.

## Limits

The comparison does not establish hardware fuse or anti-rollback acceptance, XBL loading policy, runtime ABI compatibility, boot success, Android compatibility, or an unlock result. The proprietary images and certificates are not distributed in this repository.
