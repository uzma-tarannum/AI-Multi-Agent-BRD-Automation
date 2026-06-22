import sys
from orchestrator.pipeline import BMADPipeline

def main():
    brd_path = sys.argv[1] if len(sys.argv) > 1 else "input/sample_brd.pdf"
    auto = "--auto" in sys.argv

    print("=" * 60)
    print("  AI Multi-Agent BRD Automation")
    print("=" * 60)

    pipeline = BMADPipeline(auto_approve=auto)
    result = pipeline.run(brd_path)

    print("\n" + "=" * 60)
    print("  DONE. Outputs in /outputs:")
    print("   - extracted_context.json")
    print("   - gap_report.json")
    print("   - context_filled.json")
    print("   - architecture.json")
    print("   - user_stories.json")
    print("   - qa_review.json")
    print("=" * 60)

if __name__ == "__main__":
    main()