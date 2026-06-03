with open("redflag-api/apps/profiles/urls.py", "r") as f:
    lines = f.readlines()

new_lines = []
for line in lines:
    if line.strip() == "from apps.profiles.views import PublicProfileDetailView, PublicProfileReportsListView":
        new_lines.append("from apps.profiles.views import (\n")
        new_lines.append("    PublicProfileDetailView, PublicProfileReportsListView,\n")
        new_lines.append("    ProfileEnrichView, MyEnrichmentsListView,\n")
        new_lines.append("    SuggestMergeView, MyMergeSuggestionsListView\n")
        new_lines.append(")\n")
    elif line.strip() == "]":
        new_lines.append("    path('<uuid:id>/enrich/', ProfileEnrichView.as_view(), name='profile-enrich'),\n")
        new_lines.append("    path('enrichments/my/', MyEnrichmentsListView.as_view(), name='my-enrichments'),\n")
        new_lines.append("    path('suggest-merge/', SuggestMergeView.as_view(), name='suggest-merge'),\n")
        new_lines.append("    path('merge-suggestions/my/', MyMergeSuggestionsListView.as_view(), name='my-merge-suggestions'),\n")
        new_lines.append("]\n")
    else:
        new_lines.append(line)

with open("redflag-api/apps/profiles/urls.py", "w") as f:
    f.writelines(new_lines)
