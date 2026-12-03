import os
import sys

def create_lab_readme(folder_path):
    if not os.path.isdir(folder_path):
        print(f"Error: Folder '{folder_path}' not found.")
        return

    folder_name = os.path.basename(os.path.normpath(folder_path))
    readme_path = os.path.join(folder_path, "README.md")

    # Find all PNG/JPG images in the folder
    images = sorted([f for f in os.listdir(folder_path) if f.lower().endswith(('.png', '.jpg', '.jpeg'))])

    lines = [
        f"# {folder_name}\n\n",
        "## Overview\n",
        "Write a 2-3 sentence summary of what this lab demonstrates.\n\n",
        "## Topology & Device Configuration\n"
    ]

    # Separate packet frame images from general topology/device images
    frame_images = [img for img in images if "frame" in img.lower()]
    other_images = [img for img in images if "frame" not in img.lower()]

    for img in other_images:
        label = os.path.splitext(img)[0]
        lines.append(f"### {label}\n")
        lines.append("Write your configuration notes or explanation here.\n\n")
        lines.append(f"![{label}](./{img})\n\n")

    if frame_images:
        lines.append("## Wireshark Packet Walkthrough\n\n")
        lines.append("| Frame | What I Observed |\n")
        lines.append("| --- | --- |\n")
        for img in frame_images:
            label = os.path.splitext(img)[0]
            lines.append(f"| **{label}**<br>![{label}](./{img}) | Write packet observation here. |\n")

    with open(readme_path, "w", encoding="utf-8") as f:
        f.writelines(lines)

    print(f"Success! Created {readme_path} with {len(images)} images linked.")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python generate_readme.py <path-to-lab-folder>")
    else:
        create_lab_readme(sys.argv[1])