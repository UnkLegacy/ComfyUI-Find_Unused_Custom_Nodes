#!/usr/bin/env python3
"""
ComfyUI Custom Node Usage Analyzer
Identifies which custom nodes are not being used in any workflow files.
"""

import os
import json
import re
import argparse
from pathlib import Path
from typing import Set, Dict, List


def normalize_node_name(name: str) -> str:
    """
    Normalize custom node names for comparison.
    Handles variations like hyphens, underscores, case differences.
    """
    # Remove common prefixes
    name = re.sub(r'^ComfyUI[-_]', '', name, flags=re.IGNORECASE)
    name = re.sub(r'^comfyui[-_]', '', name, flags=re.IGNORECASE)
    
    # Convert to lowercase and replace separators
    name = name.lower()
    name = name.replace('-', '').replace('_', '')
    
    return name


def extract_custom_nodes_from_workflows(workflow_dir: str) -> Dict[str, Set[str]]:
    """
    Scan all workflow JSON files and extract custom node identifiers.
    Returns a dict mapping workflow files to sets of custom node identifiers.
    """
    workflow_dir = Path(workflow_dir)
    workflow_custom_nodes = {}
    
    # Find all JSON files, excluding archive folders
    json_files = []
    for root, dirs, files in os.walk(workflow_dir):
        # Skip archive directories
        dirs[:] = [d for d in dirs if 'archive' not in d.lower()]
        
        for file in files:
            if file.endswith('.json'):
                json_files.append(Path(root) / file)
    
    print(f"Found {len(json_files)} workflow JSON files")
    
    for json_file in json_files:
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            custom_nodes = set()
            
            # Extract from main nodes
            if 'nodes' in data:
                for node in data['nodes']:
                    props = node.get('properties', {})
                    
                    # Check for aux_id (format: username/repo-name or repo-name)
                    if 'aux_id' in props and props['aux_id']:
                        custom_nodes.add(props['aux_id'])
                    
                    # Check for cnr_id (format: repo-name)
                    if 'cnr_id' in props and props['cnr_id']:
                        custom_nodes.add(props['cnr_id'])
            
            # Also check subgraphs/definitions if they exist
            if 'definitions' in data and 'subgraphs' in data['definitions']:
                for subgraph in data['definitions']['subgraphs']:
                    if 'nodes' in subgraph:
                        for node in subgraph['nodes']:
                            props = node.get('properties', {})
                            if 'aux_id' in props and props['aux_id']:
                                custom_nodes.add(props['aux_id'])
                            if 'cnr_id' in props and props['cnr_id']:
                                custom_nodes.add(props['cnr_id'])
            
            if custom_nodes:
                workflow_custom_nodes[str(json_file)] = custom_nodes
                
        except Exception as e:
            print(f"Warning: Could not parse {json_file}: {e}")
    
    return workflow_custom_nodes


def get_installed_custom_nodes(custom_nodes_dir: str) -> Set[str]:
    """
    Get list of installed custom node directories.
    """
    custom_nodes_dir = Path(custom_nodes_dir)
    installed = set()
    
    if custom_nodes_dir.exists():
        for item in custom_nodes_dir.iterdir():
            # Skip hidden directories, __pycache__, and other Python cache folders
            if item.is_dir() and not item.name.startswith('.') and item.name != '__pycache__':
                installed.add(item.name)
    
    return installed


def find_matches(installed_node: str, used_identifiers: Set[str]) -> List[str]:
    """
    Find if an installed node matches any of the used identifiers.
    Returns list of matching identifiers.
    """
    matches = []
    normalized_installed = normalize_node_name(installed_node)
    
    for identifier in used_identifiers:
        # Try direct match
        if identifier == installed_node:
            matches.append(identifier)
            continue
        
        # Try normalized match
        if normalize_node_name(identifier) == normalized_installed:
            matches.append(identifier)
            continue
        
        # For aux_id format (username/repo), check the repo part
        if '/' in identifier:
            repo_part = identifier.split('/')[-1]
            if normalize_node_name(repo_part) == normalized_installed:
                matches.append(identifier)
                continue
    
    return matches


def main():
    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description='Analyze ComfyUI workflow files to identify unused custom nodes',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  python find_unused_custom_nodes.py
  python find_unused_custom_nodes.py --detailed
        '''
    )
    parser.add_argument(
        '--detailed',
        action='store_true',
        help='Show detailed usage by workflow (default: disabled)'
    )
    
    args = parser.parse_args()
    
    # Configuration
    custom_nodes_dir = r"E:\ComfyUI_windows_portable\ComfyUI\custom_nodes"
    workflows_dir = r"E:\ComfyUI_windows_portable\ComfyUI\user\default\workflows"
    
    print("=" * 80)
    print("ComfyUI Custom Node Usage Analyzer")
    print("=" * 80)
    print()
    
    # Get installed custom nodes
    print("Scanning installed custom nodes...")
    installed_nodes = get_installed_custom_nodes(custom_nodes_dir)
    print(f"Found {len(installed_nodes)} installed custom node folders")
    print()
    
    # Extract custom nodes from workflows
    print("Analyzing workflow files...")
    workflow_nodes = extract_custom_nodes_from_workflows(workflows_dir)
    print()
    
    # Collect all used custom node identifiers
    all_used_identifiers = set()
    for nodes in workflow_nodes.values():
        all_used_identifiers.update(nodes)
    
    print(f"Found {len(all_used_identifiers)} unique custom node identifiers in workflows")
    print()
    
    # Match installed nodes to used identifiers
    used_nodes = {}
    unused_nodes = []
    
    for installed_node in sorted(installed_nodes):
        matches = find_matches(installed_node, all_used_identifiers)
        if matches:
            used_nodes[installed_node] = matches
        else:
            unused_nodes.append(installed_node)
    
    # Display results
    print("=" * 80)
    print("RESULTS")
    print("=" * 80)
    print()
    
    print(f"Used custom nodes: {len(used_nodes)}")
    print(f"Unused custom nodes: {len(unused_nodes)}")
    print()
    
    # Calculate usage frequency - count how many workflows use each custom node
    node_usage_count = {}
    for installed_node in used_nodes.keys():
        count = 0
        for workflow_file, workflow_identifiers in workflow_nodes.items():
            matches = find_matches(installed_node, workflow_identifiers)
            if matches:
                count += 1
        node_usage_count[installed_node] = count
    
    # Sort by usage count (descending)
    sorted_by_usage = sorted(node_usage_count.items(), key=lambda x: (-x[1], x[0]))
    
    print("USAGE FREQUENCY (across all workflows):")
    print("-" * 80)
    print(f"{'Custom Node':<50} {'Used in # Workflows':>25}")
    print("-" * 80)
    for node, count in sorted_by_usage:
        print(f"{node:<50} {count:>25}")
    print()
    
    if unused_nodes:
        print("UNUSED CUSTOM NODES (potentially safe to remove):")
        print("-" * 80)
        for node in sorted(unused_nodes):
            print(f"  • {node}")
        print()
    
    # Show detailed usage by workflow only if --detailed flag is used
    if args.detailed:
        print("=" * 80)
        print("DETAILED USAGE BY WORKFLOW")
        print("=" * 80)
        print()
        
        for workflow_file, nodes in sorted(workflow_nodes.items()):
            print(f"{Path(workflow_file).name}:")
            for node in sorted(nodes):
                print(f"  • {node}")
            print()
    
    # Summary
    print("=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"Total installed custom nodes: {len(installed_nodes)}")
    print(f"Custom nodes in use: {len(used_nodes)}")
    print(f"Custom nodes NOT in use: {len(unused_nodes)}")
    print(f"Workflows analyzed: {len(workflow_nodes)}")
    print()
    
    if unused_nodes:
        print("⚠ WARNING: Before removing any nodes, please verify:")
        print("  1. Some nodes may be dependencies of other nodes")
        print("  2. Node naming might not match exactly (manual verification recommended)")
        print("  3. You may want to keep some nodes for future use")
    
    print()
    if args.detailed:
        print("Analysis complete!")
    else:
        print("Analysis complete! (Use --detailed flag to see usage by workflow)")



if __name__ == "__main__":
    main()