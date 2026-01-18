#!/usr/bin/env python3
import argparse
import subprocess
import os
import sys

def main():
    parser = argparse.ArgumentParser(description="Spawn a Codex subagent to run a specific skill.")
    parser.add_argument("--task-id", required=True, help="The ID of the task to work on.")
    parser.add_argument("--skill", required=True, help="The name of the skill to activate.")
    parser.add_argument("--prompt", required=True, help="The specific instructions for the subagent.")
    parser.add_argument("--output-file", help="Path to save the subagent's final message.")
    parser.add_argument("--working-dir", default=os.getcwd(), help="The directory to run the subagent in.")
    parser.add_argument("--model", help="Specify the model to use for the subagent.")

    args = parser.parse_args()

    instruction = (
        f"Activate the skill '{args.skill}'.\n"
        f"Your task is {args.task_id}.\n"
        f"Follow these instructions: {args.prompt}\n\n"
        "When finished, provide a concise summary of your work and the outcome (COMPLETED or ABORTED)."
    )

    cmd = [
        "codex", "exec",
        "--dangerously-bypass-approvals-and-sandbox",
        "--cd", args.working_dir,
        "--add-dir", os.path.dirname(args.working_dir)  # parent dir for main project to allow for worktrees (assumes we're in base branch worktree already
    ]

    if args.model:
        cmd.extend(["--model", args.model])
    cmd.append(instruction)

    print(f"--- Spawning subagent ---\nSkill: {args.skill}\nTask:  {args.task_id}\n-------------------------")
    
    try:
        # Use Popen to allow streaming
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,  # Merge stderr into stdout for combined streaming
            text=True,
            bufsize=1,                 # Line buffering
            cwd=args.working_dir
        )

        # Prepare file if output-file is requested
        log_file = open(args.output_file, 'w') if args.output_file else None

        # 
        # Stream output in real-time
        for line in process.stdout:
            # Print to local console
            sys.stdout.write(line)
            sys.stdout.flush()
            
            # If an output file was provided, write to it as well
            if log_file:
                log_file.write(line)

        # Wait for the process to terminate and get return code
        return_code = process.wait()

        if log_file:
            log_file.close()
        
        if return_code != 0:
            print(f"\nSubagent for {args.task_id} exited with code {return_code}", file=sys.stderr)
            sys.exit(return_code)
            
        print(f"\nSubagent for {args.task_id} completed successfully.")
        
    except Exception as e:
        print(f"Error spawning subagent: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
