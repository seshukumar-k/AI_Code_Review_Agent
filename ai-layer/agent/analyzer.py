from agent.github_client import get_pull_request_diff
from agent.reviewer import review_pull_request_diff
from agent.github_client import post_review_comment


def analyze_pull_request():
    """
    Complete GitHub Pull Request review process.
    """

    print("Starting AI Code Review...")

    # Step 1: Fetch Pull Request changes
    diff_text = get_pull_request_diff()

    if not diff_text.strip():
        print("No code changes found in this Pull Request.")
        return

    print("Pull Request changes fetched successfully.")

    # Step 2: Send changes to Claude
    print("Sending code changes to Claude for review...")

    review_result = review_pull_request_diff(diff_text)

    print("AI review completed.")

    # Step 3: Post review to GitHub
    post_review_comment(review_result)

    print("AI review posted successfully on GitHub.")


if __name__ == "__main__":
    analyze_pull_request()