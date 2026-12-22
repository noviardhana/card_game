"""Menu analisis Q-table."""
from pathlib import Path

from merah_biru.analisis import FOLDER_OUTPUT_DEFAULT, AnalisatorHasil


if __name__ == "__main__":
    print("\n" + "="*80)
    print("SIMULASI TURNAMEN KARTU - ADVANCED ANALYSIS TOOL")
    print("="*80 + "\n")

    if not Path('ai_model.pkl').exists():
        print("⚠ Model file 'ai_model.pkl' not found!")
        print("Run the simulation script first to generate the model.\n")
        exit(1)

    print(f"Semua hasil (PNG & CSV) akan disimpan ke folder: '{FOLDER_OUTPUT_DEFAULT}/'\n")
    analyzer = AnalisatorHasil('ai_model.pkl')

    while True:
        print("\nAnalysis Menu:")
        print("  1.  Print Q-table (detailed)")
        print("  2.  Print Agent Statistics")
        print("  3.  Plot Q-Value Heatmap")
        print("  4.  Plot Q-Value Distribution")
        print("  5.  Compare Strategies")
        print("  6.  Export Q-table to CSV")
        print("  7.  Analisis Agresivitas vs Kekuatan Kartu")
        print("  8.  Analisis Efek Tekanan Bankroll (Banyak vs Sedikit)")
        print("  9.  Tingkat Keyakinan Keputusan (Decision Margin)")
        print("  10. Keandalan Sampel per-State (Jumlah Kunjungan)")
        print("  11. Kurva Pembelajaran (Learning Curve)")
        print("  12. Ringkasan Insight Otomatis (naratif)")
        print("  13. Generate Full Report (semua di atas)")
        print("  0.  Exit")

        choice = input("\nSelect option (0-13): ").strip()

        if choice == '1':
            verbose = input("Verbose mode? (y/n): ").strip().lower() == 'y'
            analyzer.print_q_table(verbose=verbose)
        elif choice == '2':
            analyzer.print_agent_stats()
        elif choice == '3':
            analyzer.plot_q_value_heatmap()
        elif choice == '4':
            analyzer.plot_q_value_distribution()
        elif choice == '5':
            analyzer.compare_profile_strategies()
        elif choice == '6':
            filename = input("Filename (default: q_table_export.csv): ").strip()
            if not filename:
                filename = 'q_table_export.csv'
            analyzer.export_q_table_csv(filename)
        elif choice == '7':
            analyzer.analyze_card_strength_vs_aggression()
        elif choice == '8':
            analyzer.analyze_bankroll_effect()
        elif choice == '9':
            analyzer.plot_decision_margin()
        elif choice == '10':
            analyzer.plot_state_visit_confidence()
        elif choice == '11':
            analyzer.plot_learning_curve()
        elif choice == '12':
            analyzer.generate_insight_summary()
        elif choice == '13':
            analyzer.generate_report()
        elif choice == '0':
            print("\n✓ Goodbye!\n")
            break
        else:
            print("⚠ Invalid option")
