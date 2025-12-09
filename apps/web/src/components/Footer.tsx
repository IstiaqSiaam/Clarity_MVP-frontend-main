export default function Footer() {
  return (
    <footer className="bg-gray-900 text-gray-300 mt-12 py-8">
      <div className="container">
        <div className="grid md:grid-cols-4 gap-8 mb-8">
          <div>
            <h3 className="text-white font-bold mb-4">Clarity</h3>
            <p className="text-sm">Intelligent companion for emotional well‑being</p>
          </div>
          <div>
            <h4 className="text-white font-semibold mb-4">Company</h4>
            <ul className="space-y-2 text-sm">
              <li>
                <a href="/about" className="hover:text-white">
                  About
                </a>
              </li>
              <li>
                <a href="/contact" className="hover:text-white">
                  Contact
                </a>
              </li>
            </ul>
          </div>
          <div>
            <h4 className="text-white font-semibold mb-4">Legal</h4>
            <ul className="space-y-2 text-sm">
              <li>
                <a href="/privacy" className="hover:text-white">
                  Privacy Policy
                </a>
              </li>
              <li>
                <a href="/terms" className="hover:text-white">
                  Terms
                </a>
              </li>
            </ul>
          </div>
          <div>
            <h4 className="text-white font-semibold mb-4">Stay Updated</h4>
            <form className="flex gap-2">
              <input
                placeholder="Your email"
                type="email"
                className="flex-1 px-3 py-2 rounded bg-gray-800 text-sm text-white placeholder-gray-500"
              />
              <button type="button" className="px-3 py-2 bg-accent text-white rounded text-sm">
                →
              </button>
            </form>
          </div>
        </div>
        <div className="border-t border-gray-800 pt-8 text-center text-sm">
          <p>© {new Date().getFullYear()} Clarity Journal. All rights reserved.</p>
        </div>
      </div>
    </footer>
  );
}
