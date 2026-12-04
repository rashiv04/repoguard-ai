"use client";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  BarChart,
  Bar,
} from "recharts";
import Shell from "@/components/shell";
import { api } from "@/components/api";
import { Heading, ErrorBox, Loading, Empty, Badge } from "@/components/ui";
export default function Page() {
  const { data, error, isLoading } = useQuery({
    queryKey: ["dashboard"],
    queryFn: () => api("/dashboard"),
    refetchInterval: 10000,
  });
  return (
    <Shell>
      <Heading
        eyebrow="SECURITY OVERVIEW"
        title="Your code. A clearer picture."
        description="A traceable view of repository risk, scanner coverage, and audit history."
      />
      <ErrorBox error={error} />
      {isLoading ? (
        <Loading />
      ) : (
        data && (
          <>
            <div className="stats">
              {[
                ["Repositories", data.repositories],
                ["Scans completed or attempted", data.scans],
                ["Files inventoried", data.files_inventoried],
                ["Finding occurrences", data.findings],
              ].map(([label, value], i) => (
                <motion.div
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.06 }}
                  className="panel stat"
                  key={label}
                >
                  <span>{label}</span>
                  <strong>{value.toLocaleString()}</strong>
                  <small>From persisted scan records</small>
                </motion.div>
              ))}
            </div>
            <p className="muted caption">
              {data.scope}. Semgrep files scanned: {data.files_scanned}; unknown
              in {data.coverage_unknown_scans} scans.
            </p>
            <div className="two-col">
              <section className="panel">
                <h2>
                  Finding history <span className="tag">LAST 30 SCANS</span>
                </h2>
                {data.trends.length ? (
                  <div className="chart">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={data.trends}>
                        <XAxis
                          dataKey="date"
                          tickFormatter={(v) =>
                            new Date(v).toLocaleDateString()
                          }
                          stroke="#657482"
                        />
                        <YAxis allowDecimals={false} stroke="#657482" />
                        <Tooltip
                          contentStyle={{
                            background: "#111d26",
                            border: "1px solid #31414b",
                          }}
                        />
                        <Area
                          dataKey="findings"
                          stroke="#46e1ad"
                          fill="#123b32"
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                ) : (
                  <Empty text="Your audit timeline starts here" />
                )}
              </section>
              <section className="panel">
                <h2>Risk distribution</h2>
                {data.findings ? (
                  <div className="chart">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart
                        data={Object.entries(data.severity).map(
                          ([name, count]) => ({ name, count }),
                        )}
                      >
                        <XAxis dataKey="name" stroke="#657482" />
                        <YAxis allowDecimals={false} stroke="#657482" />
                        <Tooltip />
                        <Bar
                          dataKey="count"
                          fill="#46e1ad"
                          radius={[5, 5, 0, 0]}
                        />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                ) : (
                  <Empty text="No findings recorded" />
                )}
              </section>
            </div>
            <section className="panel">
              <h2>
                Recent audits{" "}
                <Link href="/repositories" className="text-link">
                  View repositories ↗
                </Link>
              </h2>
              {!data.recent_scans.length ? (
                <Empty text="Add your first repository" />
              ) : (
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Scan</th>
                        <th>Commit</th>
                        <th>Files</th>
                        <th>Status</th>
                        <th>Created</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.recent_scans.map((s: any) => (
                        <tr key={s.id}>
                          <td>
                            <Link href={"/scans/" + s.id}>
                              {s.id.slice(0, 8)} ↗
                            </Link>
                          </td>
                          <td>
                            <code>
                              {s.commit_sha?.slice(0, 8) || "Pending / ZIP"}
                            </code>
                          </td>
                          <td>{s.file_count}</td>
                          <td>
                            <Badge value={s.status} />
                          </td>
                          <td>{new Date(s.created_at).toLocaleString()}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </>
        )
      )}
    </Shell>
  );
}
