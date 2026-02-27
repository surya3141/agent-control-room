import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'Guardian Agent',
  description: 'AI Risk Monitoring & Control System',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-dark-900 text-dark-100 antialiased">
        <div className="flex h-screen">
          {/* Sidebar */}
          <aside className="w-64 bg-dark-950 border-r border-dark-700 flex flex-col">
            <div className="p-6 border-b border-dark-700">
              <h1 className="text-xl font-bold text-white flex items-center gap-2">
                <span className="text-2xl">🛡️</span>
                <span>Guardian Agent</span>
              </h1>
              <p className="text-xs text-dark-400 mt-1">AI Risk Monitoring & Control</p>
            </div>
            <nav className="flex-1 p-4 space-y-1">
              <div className="text-xs font-semibold text-dark-500 uppercase tracking-wider mb-2 px-3">Monitoring</div>
              <NavItem href="/" icon="📊" label="Dashboard" />
              <NavItem href="/risk-monitor" icon="🛡️" label="Risk Monitor" />
              <NavItem href="/agents" icon="🤖" label="Agents" />
              <NavItem href="/runs" icon="▶️" label="Runs" />
              
              <div className="text-xs font-semibold text-dark-500 uppercase tracking-wider mt-4 mb-2 px-3">Governance</div>
              <NavItem href="/policies" icon="📋" label="Policies" />
              <NavItem href="/approvals" icon="👤" label="Approvals" />
              <NavItem href="/compliance" icon="✅" label="Compliance" />
              
              <div className="text-xs font-semibold text-dark-500 uppercase tracking-wider mt-4 mb-2 px-3">Intelligence</div>
              <NavItem href="/audit" icon="📜" label="Audit Trail" />
              <NavItem href="/analytics" icon="💰" label="Analytics" />
              <NavItem href="/replay" icon="🔄" label="Replay & Debug" />
              <NavItem href="/notifications" icon="🔔" label="Notifications" />
            </nav>
            <div className="p-4 border-t border-dark-700">
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-full bg-red-600 flex items-center justify-center text-white text-sm font-bold">G</div>
                <div>
                  <p className="text-sm font-medium text-white">Admin</p>
                  <p className="text-xs text-dark-400">guardian@acr.io</p>
                </div>
              </div>
            </div>
          </aside>

          {/* Main Content */}
          <main className="flex-1 overflow-auto">
            {children}
          </main>
        </div>
      </body>
    </html>
  );
}

function NavItem({ href, icon, label }: { href: string; icon: string; label: string }) {
  return (
    <a
      href={href}
      className="flex items-center gap-3 px-3 py-2.5 rounded-lg text-dark-300 hover:text-white hover:bg-dark-800 transition-colors group"
    >
      <span className="text-lg group-hover:scale-110 transition-transform">{icon}</span>
      <span className="text-sm font-medium">{label}</span>
    </a>
  );
}
