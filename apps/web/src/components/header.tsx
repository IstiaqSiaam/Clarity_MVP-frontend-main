'use client';

import Link from 'next/link';
import { useAuth } from '@/lib/useAuth';

export default function Header() {
  const { user, logout } = useAuth();

  return (
    <header className="bg-white border-b">
      <div className="container flex items-center justify-between py-4">
        <div className="text-xl font-semibold text-accent">
          <Link href={user ? '/dashboard' : '/'}>Clarity</Link>
        </div>

        <nav className="flex items-center gap-4">
          <Link className="text-gray-600 hover:text-gray-900" href="/how-it-works">
            How it Works
          </Link>
          <Link className="text-gray-600 hover:text-gray-900" href="/privacy">
            Privacy
          </Link>
          <Link className="text-gray-600 hover:text-gray-900" href="/testimonials">
            Testimonials
          </Link>

          {user ? (
            <>
              <Link className="px-3 py-2 rounded-md bg-gray-100 text-sm" href="/dashboard">
                Dashboard
              </Link>
              <button
                onClick={logout}
                className="ml-2 px-3 py-2 rounded-md bg-red-50 text-red-600 text-sm"
              >
                Log out
              </button>
            </>
          ) : (
            <div className="flex gap-2">
              <Link className="px-3 py-2 rounded-md border text-sm" href="/auth/login">
                Log In
              </Link>
              <Link
                className="px-3 py-2 rounded-md bg-accent text-white text-sm"
                href="/auth/signup"
              >
                Sign Up
              </Link>
            </div>
          )}
        </nav>
      </div>
    </header>
  );
}
