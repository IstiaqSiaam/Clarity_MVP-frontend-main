'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Image from 'next/image';
import Link from 'next/link';
import styles from './page.module.css';
import { useAuth } from '@/lib/useAuth';

export default function Home() {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && user) {
      router.push('/dashboard');
    }
  }, [user, loading, router]);

  if (loading || user) {
    return <div>Loading...</div>;
  }

  return (
    <div className={styles.page}>
      {/* Header */}
      <header className="flex items-center justify-between px-8 py-4 bg-white border-b">
        {/* LEFT: Logo */}
        <div className="flex-shrink-0">
          <h1 className="text-2xl font-bold text-teal-500">Clarity</h1>
        </div>

        {/* CENTER: Navigation (spaced nicely) */}
        <nav className="flex items-center gap-8">
          <Link href="/how-it-works" className="text-gray-700 hover:text-gray-900">
            How it Works
          </Link>
          <Link href="/privacy" className="text-gray-700 hover:text-gray-900">
            Privacy
          </Link>
          <Link href="/testimonials" className="text-gray-700 hover:text-gray-900">
            Testimonials
          </Link>
        </nav>

        {/* RIGHT: Auth Buttons */}
        <div className="flex items-center gap-4">
          <Link
            href="/auth/login"
            className="bg-teal-500 text-white px-6 py-2 rounded-md hover:bg-teal-600"
          >
            Log In
          </Link>
          <Link
            href="/auth/signup"
            className="bg-white border border-teal-500 text-teal-500 px-6 py-2 rounded-md hover:bg-teal-50"
          >
            Sign Up
          </Link>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-8 py-12">
        {/* Hero Section */}
        <section className="bg-gray-200 rounded-lg p-16 text-center mb-12">
          <div className="max-w-3xl mx-auto">
            <h1 className="text-5xl font-bold leading-tight">
              Write. Reflect. <span className="text-teal-500">Discover Clarity.</span>
            </h1>
            <p className="text-gray-600 mt-4 text-lg">
              Your intelligent journaling companion for emotional insight and growth.
            </p>

            <div className="mt-8 flex justify-center gap-4">
              <Link
                href="/auth/signup"
                className="inline-block bg-teal-500 text-white px-8 py-3 rounded-md font-semibold hover:bg-teal-600"
              >
                Start Journaling Free
              </Link>
              <Link
                href="/how-it-works"
                className="inline-block bg-white border-2 border-gray-300 px-8 py-3 rounded-md text-gray-700 font-semibold hover:border-gray-400"
              >
                Learn More
              </Link>
            </div>
          </div>
        </section>

        {/* Features Section */}
        <section className="text-center py-12 mb-12">
          <h2 className="text-3xl font-bold mb-12">How Clarity Works in 3 Simple Steps</h2>
          <div className="grid md:grid-cols-3 gap-8">
            <div className="bg-white border-2 border-gray-200 rounded-lg p-8">
              <div className="text-5xl mb-4 text-teal-500">✎</div>
              <h3 className="text-xl font-semibold mb-3">Write Freely</h3>
              <p className="text-gray-600 text-sm leading-relaxed">
                Pour your thoughts, feelings, and daily experiences into your private digital
                journal. No rules, no judgment.
              </p>
            </div>
            <div className="bg-white border-2 border-gray-200 rounded-lg p-8">
              <div className="text-5xl mb-4 text-teal-500">⊕</div>
              <h3 className="text-xl font-semibold mb-3">AI Analyzes</h3>
              <p className="text-gray-600 text-sm leading-relaxed">
                Our intelligent companion identifies patterns, emotions, and underlying themes in
                your writing automatically.
              </p>
            </div>
            <div className="bg-white border-2 border-gray-200 rounded-lg p-8">
              <div className="text-5xl mb-4 text-teal-500">↗</div>
              <h3 className="text-xl font-semibold mb-3">See Insights</h3>
              <p className="text-gray-600 text-sm leading-relaxed">
                Gain visual charts and summarized reflections to help you track moods, identify
                triggers, and foster personal growth.
              </p>
            </div>
          </div>
        </section>

        {/* Privacy Section */}
        <section className="bg-gray-100 rounded-lg p-12 text-center mb-12 border border-gray-200">
          <div className="max-w-3xl mx-auto">
            <div className="text-5xl mb-4">🔒</div>
            <h3 className="text-2xl font-semibold mb-4">Absolute Privacy Guarantee</h3>
            <p className="text-gray-600 italic leading-relaxed">
              "Your thoughts are yours — **fully encrypted** at rest and in transit, and **never
              shared or sold** to third parties. We are simply a tool for your self-discovery."
            </p>
          </div>
        </section>

        {/* Testimonials Section */}
        <section className="py-12 text-center mb-12">
          <h2 className="text-3xl font-bold mb-12">What Our Users Are Discovering</h2>
          <div className="grid md:grid-cols-3 gap-8">
            <div className="bg-white border-2 border-gray-200 rounded-lg p-6">
              <p className="text-gray-600 italic mb-6 text-sm leading-relaxed">
                "I finally understand why I get stressed on Sunday evenings. The AI pattern flagged
                a pattern I never saw before. Truly life changing!"
              </p>
              <div className="flex items-center gap-3">
                <div className="w-12 h-12 bg-teal-500 rounded-full flex-shrink-0"></div>
                <div className="text-left">
                  <p className="font-semibold text-sm">Taylor M.</p>
                  <p className="text-xs text-gray-500">Verified User</p>
                </div>
              </div>
            </div>
            <div className="bg-white border-2 border-gray-200 rounded-lg p-6">
              <p className="text-gray-600 italic mb-6 text-sm leading-relaxed">
                "The interface is so clean and inviting. It actually makes me *want* to journal
                every day. The most intuitive tool I've tried by far."
              </p>
              <div className="flex items-center gap-3">
                <div className="w-12 h-12 bg-purple-500 rounded-full flex-shrink-0"></div>
                <div className="text-left">
                  <p className="font-semibold text-sm">Kiran S.</p>
                  <p className="text-xs text-gray-500">Student</p>
                </div>
              </div>
            </div>
            <div className="bg-white border-2 border-gray-200 rounded-lg p-6">
              <p className="text-gray-600 italic mb-6 text-sm leading-relaxed">
                "As a busy professional, the AI summaries save me time AND give me therapeutic
                benefit of self-reflection."
              </p>
              <div className="flex items-center gap-3">
                <div className="w-12 h-12 bg-blue-500 rounded-full flex-shrink-0"></div>
                <div className="text-left">
                  <p className="font-semibold text-sm">Javier P.</p>
                  <p className="text-xs text-gray-500">Entrepreneur</p>
                </div>
              </div>
            </div>
          </div>
          <div className="mt-8">
            <Link
              href="/testimonials"
              className="text-teal-500 font-semibold hover:underline text-sm"
            >
              Read More Success Stories →
            </Link>
          </div>
        </section>

        {/* CTA Banner */}
        <section className="bg-teal-500 text-white rounded-lg p-16 text-center mb-12">
          <h2 className="text-4xl font-bold mb-4">Ready to find your Clarity?</h2>
          <p className="mt-4 text-lg opacity-90 mb-8">
            Start your free account today and begin your journey to emotional insight.
          </p>
          <div>
            <Link
              href="/auth/signup"
              className="inline-block bg-white text-teal-500 px-8 py-3 rounded-md font-semibold hover:bg-gray-100"
            >
              Start Journaling Free
            </Link>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="bg-gray-800 text-white px-8 py-12">
        <div className="max-w-6xl mx-auto grid grid-cols-4 gap-8">
          <div>
            <div className="text-2xl font-bold mb-4">Clarity</div>
            <p className="text-gray-400 text-sm">
              Intelligent journaling for emotional well-being.
            </p>
          </div>
          <div>
            <h4 className="font-semibold mb-4">Company</h4>
            <ul className="space-y-2 text-sm text-gray-400">
              <li>
                <Link href="/about" className="hover:text-white">
                  About
                </Link>
              </li>
              <li>
                <Link href="/contact" className="hover:text-white">
                  Contact
                </Link>
              </li>
            </ul>
          </div>
          <div>
            <h4 className="font-semibold mb-4">Legal</h4>
            <ul className="space-y-2 text-sm text-gray-400">
              <li>
                <Link href="/privacy" className="hover:text-white">
                  Privacy Policy
                </Link>
              </li>
              <li>
                <Link href="/terms" className="hover:text-white">
                  Terms
                </Link>
              </li>
            </ul>
          </div>
          <div>
            <h4 className="font-semibold mb-4">Stay Updated</h4>
            <p className="text-gray-400 text-sm mb-4">
              Get tips on mental wellness and feature updates.
            </p>
            <div className="flex gap-2">
              <input
                type="email"
                placeholder="Your email"
                className="flex-1 px-4 py-2 rounded-md text-gray-900 text-sm"
              />
              <button className="bg-teal-500 text-white px-4 py-2 rounded-md hover:bg-teal-600">
                →
              </button>
            </div>
          </div>
        </div>
        <div className="max-w-6xl mx-auto mt-12 pt-8 border-t border-gray-700 text-center text-sm text-gray-400">
          © 2025 Clarity Journal. All rights reserved.
        </div>
      </footer>
    </div>
  );
}
