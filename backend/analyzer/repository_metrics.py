
class RepositoryMetrics:

    def __init__(self, scan_results):
        self.scan_results = scan_results

    def calculate_group(self, results):
        files_analyzed = 0
        total_lines = 0
        total_functions = 0
        total_classes = 0

        complexities = []
        function_lengths = []
        arguments = []

        for result in results:
            if "error" in result:
                continue

            files_analyzed += 1

            total_lines += result.get(
                "lines_of_code", 0
            )

            total_functions += len(
                result.get("functions", [])
            )

            total_classes += len(
                result.get("classes", [])
            )

            for function in result.get("functions", []):
                complexities.append(
                    function.get("complexity", 1)
                )

                function_lengths.append(
                    function.get("length", 0)
                )

                arguments.append(
                    function.get("arguments", 0)
                )

        return {
            "files_analyzed": files_analyzed,
            "total_lines_of_code": total_lines,
            "total_functions": total_functions,
            "total_classes": total_classes,

            "average_complexity": round(
                sum(complexities) / len(complexities), 2
            ) if complexities else 0,

            "maximum_complexity": max(
                complexities, default=0
            ),

            "average_function_length": round(
                sum(function_lengths) / len(function_lengths), 2
            ) if function_lengths else 0,

            "maximum_function_length": max(
                function_lengths, default=0
            ),

            "average_arguments": round(
                sum(arguments) / len(arguments), 2
            ) if arguments else 0,

            "maximum_arguments": max(
                arguments, default=0
            )
        }

    def calculate(self):

        production_results = [
            result for result in self.scan_results
            if result.get("code_type", "production") == "production"
        ]

        test_results = [
            result for result in self.scan_results
            if result.get("code_type") == "test"
        ]

        all_metrics = self.calculate_group(
            self.scan_results
        )

        production_metrics = self.calculate_group(
            production_results
        )

        test_metrics = self.calculate_group(
            test_results
        )

        return {
            **all_metrics,

            "production_metrics": production_metrics,
            "test_metrics": test_metrics
        }
