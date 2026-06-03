with open("redflag-api/apps/profiles/serializers.py", "r") as f:
    lines = f.readlines()

new_lines = []
for line in lines:
    if "pass # Relax active check unless strictly needed, but let's add it." in line:
        pass
    elif "            # raise serializers.ValidationError(\"Both profiles must be active.\")" in line:
        new_lines.append("        if profile_a.status != 'active' or profile_b.status != 'active':\n")
        new_lines.append("            raise serializers.ValidationError(\"Both profiles must be active.\")\n")
    else:
        new_lines.append(line)

with open("redflag-api/apps/profiles/serializers.py", "w") as f:
    f.writelines(new_lines)
