# Trading Archive Workspace

Trading чиглэлээр суулгасан 16 Codex skill-ийн зургаан эх ZIP-ийг нэг хавтсаас таньж, төсөл тус бүрийг `projects/` дотор өөрийн хавтаст нь задлах Python хэрэгсэл. `catalog.json` файлд SHA-256 хэш, эх сурвалж, хувилбар болон лицензийн мэдээллийг бүртгэсэн. Day Trader Skill-ийн ижил агуулгатай нэмэлт хуулбарыг хэшээр танина.

Day Trader Skill нь арван нэгэн `trader-*` skill-ийн эх. AI-Trader, Kronos, StockSharp, TradingAgents, Vibe Trading архив бүр нэг тусдаа Codex skill-тэй холбоотой. Эх файлуудыг агуулсан хувийн багцыг задалсан бол `--archives`-д багцын `source-zips/` хавтсыг өгч болно.

## Windows дээр ажиллуулах

Python 3.10 ба түүнээс шинэ хувилбар хэрэгтэй. Энэ репозиторын хавтсаас PowerShell нээгээд эхлээд архивуудаа шалгаарай.

```powershell
python assemble.py --archives "$env:USERPROFILE\Downloads" --check-only
```

Дараа нь архивуудыг нэг ажлын хавтас руу задлана. ZIP файлууд өөр хавтаст байгаа бол тэр замаа `--archives`-д өгнө.

```powershell
python assemble.py --archives "$env:USERPROFILE\Downloads"
```

Төсөл бүрийн файлууд `projects/` дотор тусдаа хавтаст байна. Задлагч ZIP доторх кодыг ажиллуулахгүй. Симбол холбоос болон ZIP-д хадгалсан Git мета өгөгдлийг задлахгүй.

## GitHub-д нийтлэх

1. [GitHub-д шинэ репозитор](https://github.com/new) нээгээд `trading-archive-workspace` нэр өгч **Public** сонгоно. Үндсэн README, `.gitignore`, лицензээ энэ багцаас оруулах учраас GitHub-ээр шинээр үүсгэх тохиргоог хоосон үлдээнэ.
2. Нийтлэхэд зориулсан ZIP-ийг задална. Хоосон репозиторын **uploading an existing file** холбоосоор задалсан хавтасны доторх файлуудыг оруулна. `.gitignore` файлыг хамт оруулаад commit хийнэ. Git ашигладаг бол эдгээр файлыг commit хийгээд өөрийн repo руу `git push` хийж болно. [GitHub-д файл оруулах заавар](https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository)

Нийтийн репозиторт задлагч, `catalog.json`, энэ заавар болон тестүүд орно. Татсан ZIP болон задлагдсан гуравдагч талын эх код таны компьютерт үлдэнэ. `projects/` нь Git-д бүртгэгдэхгүй. Энэ хэрэгслийн MIT лиценз зөвхөн энд шинээр бичсэн хэрэгсэл, заавар, тестэд үйлчилнэ. Эх төсөл бүр өөрийн лицензийн нөхцөлтэй.

## Тест

```powershell
python -B -m unittest discover -s tests -v
```
