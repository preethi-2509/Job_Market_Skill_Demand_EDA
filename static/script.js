document.addEventListener("DOMContentLoaded", function () {

    console.log("Job Market Skill Demand Analyzer loaded.");

    const searchForm = document.getElementById("searchForm");
    const searchResults = document.getElementById("searchResults");

    if (searchForm) {

        searchForm.addEventListener("submit", async function (event) {

            event.preventDefault();

            const query = document.getElementById("searchQuery")?.value || "";
            const location = document.getElementById("searchLocation")?.value || "";
            const industry = document.getElementById("searchIndustry")?.value || "";

            const params = new URLSearchParams({
                query: query,
                location: location,
                industry: industry
            });

            try {

                const response = await fetch(
                    "/search-jobs?" + params.toString()
                );

                const data = await response.json();

                if (!data.success) {

                    searchResults.innerHTML = `
                        <div class="alert">
                            ${data.message || "Search failed."}
                        </div>
                    `;

                    return;
                }

                if (data.jobs.length === 0) {

                    searchResults.innerHTML = `
                        <div class="alert">
                            No jobs found. Try another search.
                        </div>
                    `;

                    return;
                }

                let html = `
                    <div class="table-container">
                        <table>
                            <thead>
                                <tr>
                                    <th>Job Title</th>
                                    <th>Industry</th>
                                    <th>Location</th>
                                    <th>Salary</th>
                                    <th>Experience</th>
                                    <th>Remote</th>
                                </tr>
                            </thead>
                            <tbody>
                `;

                data.jobs.forEach(function (job) {

                    html += `
                        <tr>

                            <td>
                                ${job.job_title || "-"}
                            </td>

                            <td>
                                ${job.industry || "-"}
                            </td>

                            <td>
                                ${job.location || "-"}
                            </td>

                            <td>
                                $${Number(job.salary_usd || 0).toLocaleString()}
                            </td>

                            <td>
                                ${job.experience_years || 0} years
                            </td>

                            <td>
                                ${job.remote_option || "-"}
                            </td>

                        </tr>
                    `;

                });

                html += `
                            </tbody>
                        </table>
                    </div>
                `;

                searchResults.innerHTML = html;

            } catch (error) {

                console.error(error);

                searchResults.innerHTML = `
                    <div class="alert">
                        Unable to connect to the server.
                    </div>
                `;
            }
        });
    }

});