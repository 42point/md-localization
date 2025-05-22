import os
import markdown
import language_tool_python

tool = language_tool_python.LanguageTool('en-US')

def extract_text_from_md(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        text = f.read()
    html = markdown.markdown(text)
    return html.replace('<', ' ').replace('>', ' ')

folder = 'translated'
report = []

# Рекурсивный обход всех .md файлов
for root, _, files in os.walk(folder):
    for filename in files:
        if filename.endswith(".md"):
            full_path = os.path.join(root, filename)
            relative_path = os.path.relpath(full_path, folder)
            try:
                content = extract_text_from_md(full_path)
                matches = tool.check(content)
                if matches:
                    report.append((relative_path, matches))
            except Exception as e:
                report.append((relative_path, [f"ERROR: {str(e)}"]))

# Сохраняем результат
with open("localization_report.txt", "w", encoding="utf-8") as f:
    for path, matches in report:
        f.write(f"FILE: {path}\n")
        for match in matches:
            if isinstance(match, str):
                f.write(f"  - {match}\n")
            else:
                f.write(f"  - {match.ruleId} | {match.message} | {match.context}\n")
        f.write("\n")
