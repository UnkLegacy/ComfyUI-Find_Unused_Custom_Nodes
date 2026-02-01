# ComfyUI Custom Node Usage Analyzer

Identifies which custom nodes are not being used in any of your ComfyUI workflows.

## Installation

1. Place `find_unused_custom_nodes.py` in your ComfyUI `custom_nodes` root folder:
   ```
   E:\ComfyUI_windows_portable\ComfyUI\custom_nodes\
   ```

2. No additional dependencies required - uses Python standard library only.

## Usage

### Basic Usage
```bash
python find_unused_custom_nodes.py
```

This will:
- Scan all installed custom nodes
- Analyze all workflow JSON files (recursively, ignoring archive folders)
- Show usage frequency across workflows
- List unused custom nodes

### Detailed Output
```bash
python find_unused_custom_nodes.py --detailed
```

Includes all of the above plus a breakdown of which custom nodes are used in each workflow file.

## Notes

- The script automatically skips folders containing "archive" in the name
- Only reports findings - never modifies or deletes anything
- Review the unused list carefully before removing any nodes