# Reproduction and data terms

## Clean checkout

The December 3, 2026 verification run used Python 3.12.2 on macOS ARM64 and a fresh clone of the repository at research commit `baa9cc1511221f1cb3eb94275a992771afb12212`, a new virtual environment, and a no-cache install from the pinned plotting and analysis locks. No files were copied from the working checkout. The source downloader verifies file hashes or archive member hashes before validation. The [README](../README.md#run-the-project) gives the execution order. This is a replay of the frozen analyses and existing sensitivities.

## Clean-run results

All five source files downloaded directly and passed checksum validation. The full unittest discovery run passed all 33 tests, including the independent Table 2 golden-value regression and the archive-dependent tests. Both independent verifiers passed. The Table 2 verifier reconstructed 28 variant summaries and 252 decade rows. The extension verifier rebuilt the 645 and 595 primary pairs, both 661-date fixed-five runs, the fixed-five results restricted to primary dates, the calendar paths and charges, and the uncertainty checks.

The generated Table 2 summary and frozen headline JSON were byte-identical to the committed files. The entire generated extension results JSON, including the fixed-five sensitivities and realized-risk diagnostics, was also byte-identical. All three regenerated PNGs matched their committed copies byte for byte. The first Matplotlib invocation emitted a cache-directory warning and completed figure generation. The frozen tag still points to `c14ee13cdaeafa3749e88e49ce9cd1c6b883875e`.

## Repository privacy and source terms

The privacy review covered the final tracked tree, ignored paths, and all nine reachable research commits across the branch and tag refs. It enumerated file paths, checked 84 distinct historical blobs for common credential signatures, local user paths and private document markers, and reviewed commit author metadata and the contents of derived artifacts. Within that scope, no raw archives, prepared factor panels, assigned PDFs, confidential material, correspondence, credentials, or personal email addresses were found. Git records the repository owner's GitHub login and GitHub-generated no-reply address. The committed tables contain derived results and some aggregate calendar portfolio observations. Raw downloads, prepared panels, large cohort archives, and local environments are ignored.

- **CZ.** The current OpenAP catalog labels its data CC BY 4.0. This project attributes the historical March 2022 release and downloads files from the provider. The source files are outside Git. [Catalog and license](https://huggingface.co/datasets/OpenSourceAP/CrossSection)
- **JKP.** The maintained project's repository data license is CC BY-NC 4.0. Its scope does not establish redistribution permission for the exact February 2022 legacy archive. The code and data have separate terms. Keep the archive and member tables out of public Git and retain citation, version, transformations, and hashes for derived outputs. [Current data license](https://github.com/bkelly-lab/jkp-data/blob/main/DATA_LICENSE) · [Legacy publication archive references](https://github.com/bkelly-lab/ReplicationCrisis)
- **Kenneth French.** The historical U.S. factors are downloaded directly from the Data Library. This review did not establish a separate redistribution grant for the July 2022 archive, and the archive is absent from Git. [Historical data cuts](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/f-f_factors_archive.html)
- **Paper and external code.** The project cites the working paper and links to external implementations for provenance. The assigned PDF and copies of external implementation files are absent from the examined history. The repository has no project-code license file. Public visibility and an open-source license are separate choices. [Source review](extension_feasibility.md)

The review covers the tracked files and Git history at the time of the clean run. Release attachments, Actions logs, and local scratch files fall outside that scope.
