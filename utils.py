import csv
import io

def export_issues_csv(issues):
    fields = ["id","title","category","location","urgency","description","impact","status","reporter","votes","created_at"]
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(issues)
    return buffer.getvalue().encode("utf-8")
