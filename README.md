# Trading Archive Workspace

A Python tool that identifies the six source ZIP archives associated with 16 Codex trading skills and extracts each project into its own folder under `projects/`. The `catalog.json` file records SHA-256 checksums, upstream sources, revisions, and license information. The tool recognizes identical copies of the Day Trader Skill archive by their checksum.

Day Trader Skill supplies eleven `trader-*` skills. AI-Trader, Kronos, StockSharp, TradingAgents, and Vibe Trading each correspond to a separate Codex skill. If you have unpacked the local bundle containing the original archives, you can pass its `source-zips/` folder to `--archives`.

## Run on Windows

Install Python 3.10 or later. Open PowerShell in this repository and check the archives first.

```powershell
python assemble.py --archives "$env:USERPROFILE\Downloads" --check-only
```

Then extract the archives into the workspace. If your ZIP files are in another folder, pass that path to `--archives`.

```powershell
python assemble.py --archives "$env:USERPROFILE\Downloads"
```

Each project gets a separate directory inside `projects/`. The importer extracts files without running any code from the archives. It skips symbolic links and Git metadata stored in the ZIP files.

## Publish your own copy to GitHub

1. [Create a new GitHub repository](https://github.com/new), name it `trading-archive-workspace`, and select **Public**. Leave the README, `.gitignore`, and license options empty so you can add the files included here.
2. Unpack the publication ZIP. In the empty repository, select **uploading an existing file**, add the extracted files, including `.gitignore`, and commit them. You can also commit these files locally and use `git push`. [GitHub file upload instructions](https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository)

The public repository contains the importer, `catalog.json`, this README, and the tests. The downloaded ZIP files and extracted third-party source code stay on your computer. Git ignores `projects/`. This repository’s MIT license covers its original importer, documentation, and tests. Each upstream project has its own license terms.

## Run the tests

```powershell
python -B -m unittest discover -s tests -v
```
