"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import Image from "next/image";
import { motion, useScroll, useTransform, AnimatePresence } from "framer-motion";
import {
  ArrowRight,
  Menu,
  X,
  CheckCircle2,
  ShieldCheck,
  Brain,
  MapPin,
  TrendingUp,
  Languages,
  Play,
  Globe,
  Twitter,
  Linkedin,
  Github,
  Lock,
  Clock,
  FileText,
  Smartphone
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";
import { ModeToggle } from "@/components/ui/mode-toggle";

// Animations
const fadeUp: any = {
  initial: { opacity: 0, y: 20 },
  whileInView: { opacity: 1, y: 0 },
  viewport: { once: true },
  transition: { duration: 0.6 }
};

const staggerContainer = {
  initial: {},
  whileInView: { transition: { staggerChildren: 0.1 } },
  viewport: { once: true }
};

const hoverScale = {
  whileHover: { scale: 1.02, transition: { duration: 0.2 } }
};

export default function LandingPage() {
  const [isScrolled, setIsScrolled] = useState(false);

  useEffect(() => {
    const handleScroll = () => {
      setIsScrolled(window.scrollY > 20);
    };
    window.addEventListener("scroll", handleScroll);
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  return (
    <div className="min-h-screen bg-background font-sans selection:bg-primary/20">

      {/* --- Section 1: Navigation Bar --- */}
      <motion.header
        className={`fixed top-0 left-0 right-0 z-50 transition-all duration-300 ${isScrolled ? "bg-background/80 backdrop-blur-md shadow-sm py-3" : "bg-transparent py-5"
          }`}
        initial={{ y: -100 }}
        animate={{ y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <div className="container mx-auto px-4 md:px-6 flex items-center justify-between">
          <Link href="/" className="flex items-center gap-2 group">
            <div className="relative w-8 h-8 flex items-center justify-center bg-primary rounded-lg text-primary-foreground">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <span className="text-xl font-bold tracking-tight group-hover:text-primary transition-colors">
              CivicLens
            </span>
          </Link>

          {/* Desktop Nav */}
          <nav className="hidden md:flex items-center gap-8">
            {["Features", "How It Works", "Impact", "Testimonials"].map((item) => (
              <Link
                key={item}
                href={`#${item.toLowerCase().replace(/\s+/g, "-")}`}
                className="text-sm font-medium text-muted-foreground hover:text-primary transition-colors"
              >
                {item}
              </Link>
            ))}
          </nav>

          <div className="hidden md:flex items-center gap-4">
            <ModeToggle />
            <a href="http://localhost:3000" target="_blank" rel="noopener noreferrer">
              <Button size="default" className="gap-2 shadow-lg shadow-primary/20">
                Go to Dashboard <ArrowRight className="w-4 h-4" />
              </Button>
            </a>
          </div>

          {/* Mobile Menu */}
          <div className="md:hidden flex items-center gap-4">
            <ModeToggle />
            <Sheet>
              <SheetTrigger asChild>
                <Button variant="ghost" size="icon">
                  <Menu className="w-5 h-5" />
                </Button>
              </SheetTrigger>
              <SheetContent>
                <div className="flex flex-col gap-6 mt-10">
                  {["Features", "How It Works", "Impact", "Testimonials"].map((item) => (
                    <Link
                      key={item}
                      href={`#${item.toLowerCase().replace(/\s+/g, "-")}`}
                      className="text-lg font-medium hover:text-primary"
                    >
                      {item}
                    </Link>
                  ))}
                  <a href="http://localhost:3000" target="_blank" rel="noopener noreferrer" className="w-full">
                    <Button className="w-full gap-2">
                      Access Dashboard <ArrowRight className="w-4 h-4" />
                    </Button>
                  </a>
                </div>
              </SheetContent>
            </Sheet>
          </div>
        </div>
      </motion.header>

      <main>
        {/* --- Section 2: Hero Section --- */}
        <section className="relative pt-32 pb-20 md:pt-48 md:pb-32 overflow-hidden">
          {/* Background decorative blobs */}
          <div className="absolute top-20 right-0 -z-10 w-[600px] h-[600px] bg-primary/5 rounded-full blur-3xl opacity-50 animate-pulse" />
          <div className="absolute bottom-0 left-0 -z-10 w-[400px] h-[400px] bg-secondary/5 rounded-full blur-3xl opacity-50" />

          <div className="container mx-auto px-4 md:px-6">
            <div className="grid md:grid-cols-2 gap-12 items-center">
              <motion.div
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ duration: 0.6 }}
                className="space-y-6"
              >
                <div className="flex gap-2">
                  <Badge variant="secondary" className="px-3 py-1 text-sm bg-blue-100 text-blue-700 hover:bg-blue-200 dark:bg-blue-900/30 dark:text-blue-300">
                    <Brain className="w-3 h-3 mr-1" /> AI-Powered
                  </Badge>
                  <Badge variant="outline" className="px-3 py-1 text-sm border-green-500/30 text-green-600 dark:text-green-400">
                    <ShieldCheck className="w-3 h-3 mr-1" /> Blockchain Verified
                  </Badge>
                </div>

                <h1 className="text-4xl md:text-6xl font-bold leading-tight tracking-tighter">
                  Transform Your City with <span className="text-primary">Intelligent</span> Governance
                </h1>

                <p className="text-lg md:text-xl text-muted-foreground leading-relaxed max-w-[540px]">
                  Report, track, and resolve civic issues transparently. We combine AI prioritization with blockchain accountability to make cities safer, faster.
                </p>

                <div className="flex flex-wrap gap-4 pt-4">
                  <a href="http://localhost:3000" target="_blank" rel="noopener noreferrer">
                    <Button size="lg" className="h-12 px-8 text-base shadow-xl shadow-primary/20 hover:scale-105 transition-transform">
                      Access Dashboard
                    </Button>
                  </a>
                  <Button size="lg" variant="outline" className="h-12 px-8 text-base gap-2 hover:bg-secondary/10">
                    <Play className="w-4 h-4" /> Watch Demo
                  </Button>
                </div>

                <div className="pt-8 flex items-center gap-4 text-sm text-muted-foreground">
                  <div className="flex -space-x-3">
                    {[1, 2, 3].map((i) => (
                      <div key={i} className="w-10 h-10 rounded-full border-2 border-background bg-gray-100 overflow-hidden relative">
                        <Image
                          src={`https://images.unsplash.com/photo-${i === 1 ? '1534528741775-53994a69daeb' : i === 2 ? '1506794778202-cad84cf45f1d' : '1507003211169-0a1dd7228f2d'}?w=100&h=100&fit=crop`}
                          alt="User"
                          fill
                          className="object-cover"
                        />
                      </div>
                    ))}
                  </div>
                  <p><span className="font-bold text-foreground">Hackathon prototype</span>, not a live municipal service</p>
                </div>
              </motion.div>

              <motion.div
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ duration: 0.8, delay: 0.2 }}
                className="relative"
              >
                <div className="aspect-[4/3] relative rounded-2xl overflow-hidden shadow-2xl border bg-card/50 backdrop-blur">
                  <div className="absolute inset-0 bg-gradient-to-tr from-primary/10 to-transparent z-10" />
                  {/* Placeholder for "Modern Indian cityscape with digital overlay" - using high quality unsplash city/tech image */}
                  <Image
                    src="https://images.unsplash.com/photo-1480714378408-67cf0d13bc1b?q=80&w=2070&auto=format&fit=crop"
                    alt="Smart City Dashboard Visualization"
                    fill
                    className="object-cover"
                    priority
                  />

                  {/* Floating UI Elements matching "AI elements" description */}
                  <motion.div
                    initial={{ y: 20, opacity: 0 }}
                    animate={{ y: 0, opacity: 1 }}
                    transition={{ delay: 0.8 }}
                    className="absolute bottom-6 left-6 right-6 z-20 bg-background/90 backdrop-blur-md p-4 rounded-xl shadow-lg border border-border"
                  >
                    <div className="flex items-center gap-4">
                      <div className="h-10 w-10 rounded-full bg-green-100 flex items-center justify-center text-green-600">
                        <CheckCircle2 className="w-6 h-6" />
                      </div>
                      <div>
                        <p className="font-semibold">Issue Resolved: Pothole #4292</p>
                        <p className="text-xs text-muted-foreground">Verified via Blockchain • 2 mins ago</p>
                      </div>
                    </div>
                  </motion.div>
                </div>
              </motion.div>
            </div>
          </div>
        </section>

        {/* --- Section 3: Problem Statement --- */}
        <section className="py-20 bg-secondary/5">
          <div className="container mx-auto px-4 md:px-6">
            <motion.div
              {...fadeUp}
              className="text-center max-w-2xl mx-auto mb-16"
            >
              <h2 className="text-3xl font-bold mb-4">Civic Issues Shouldn't Wait Weeks</h2>
              <p className="text-muted-foreground text-lg">
                Traditional governance systems are overwhelmed. We solving the bottleneck with technology.
              </p>
            </motion.div>

            <motion.div
              variants={staggerContainer}
              initial="initial"
              whileInView="whileInView"
              viewport={{ once: true }}
              className="grid md:grid-cols-3 gap-8"
            >
              {[
                {
                  icon: Clock,
                  title: "Slow Response",
                  desc: "Average resolution time > 14 days due to manual sorting.",
                  color: "text-red-500",
                  bg: "bg-red-500/10"
                },
                {
                  icon: FileText,
                  title: "Lack of Transparency",
                  desc: "Citizens never know if their report was actually seen.",
                  color: "text-amber-500",
                  bg: "bg-amber-500/10"
                },
                {
                  icon: TrendingUp,
                  title: "Inefficient Routing",
                  desc: "30% of complaints go to the wrong department.",
                  color: "text-blue-500",
                  bg: "bg-blue-500/10"
                }
              ].map((item, i) => (
                <motion.div key={i} variants={fadeUp}>
                  <Card className="border-none shadow-md hover:shadow-xl transition-all duration-300">
                    <CardHeader>
                      <div className={`w-12 h-12 rounded-lg ${item.bg} ${item.color} flex items-center justify-center mb-4`}>
                        <item.icon className="w-6 h-6" />
                      </div>
                      <CardTitle>{item.title}</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <p className="text-muted-foreground">{item.desc}</p>
                    </CardContent>
                  </Card>
                </motion.div>
              ))}
            </motion.div>
          </div>
        </section>

        {/* --- Section 4: Features --- */}
        <section id="features" className="py-24">
          <div className="container mx-auto px-4 md:px-6">
            <motion.div {...fadeUp} className="text-center mb-16">
              <Badge variant="outline" className="mb-4">Technology Stack</Badge>
              <h2 className="text-3xl md:text-4xl font-bold mb-4">Powered by Smart Technology</h2>
              <p className="text-muted-foreground max-w-2xl mx-auto">
                Our platform integrates advanced AI and blockchain to create a seamless governance experience.
              </p>
            </motion.div>

            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
              {[
                {
                  icon: Brain,
                  title: "AI Priority Resolution",
                  desc: "Computer vision analyzes images to auto-categorize severity."
                },
                {
                  icon: MapPin,
                  title: "Auto Ward Detection",
                  desc: "GPS-based routing to the exact responsible officer."
                },
                {
                  icon: ShieldCheck,
                  title: "Duplicate Prevention",
                  desc: "Smart algorithms merge duplicate reports automatically."
                },
                {
                  icon: TrendingUp,
                  title: "Predictive Risk Mapping",
                  desc: "Identify infrastructure failure risks before they happen."
                },
                {
                  icon: Lock,
                  title: "Blockchain Audit Trail",
                  desc: "Every action is hashed on-chain for 100% accountability."
                },
                {
                  icon: Languages,
                  title: "Multilingual Support",
                  desc: "Report issues in your preferred regional language."
                }
              ].map((feature, i) => (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, y: 20 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.1 }}
                  viewport={{ once: true }}
                >
                  <Card className="h-full hover:border-primary/50 transition-colors group">
                    <CardHeader>
                      <feature.icon className="w-10 h-10 text-primary mb-2 group-hover:scale-110 transition-transform" />
                      <CardTitle className="text-xl">{feature.title}</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <p className="text-muted-foreground">{feature.desc}</p>
                    </CardContent>
                  </Card>
                </motion.div>
              ))}
            </div>
          </div>
        </section>

        {/* --- Section 5: How It Works --- */}
        <section id="how-it-works" className="py-24 bg-slate-50 dark:bg-slate-900/50">
          <div className="container mx-auto px-4 md:px-6">
            <motion.div {...fadeUp} className="text-center mb-16">
              <h2 className="text-3xl md:text-4xl font-bold mb-4">Simple. Fast. Transparent.</h2>
              <p className="text-muted-foreground">From report to resolution in 4 steps.</p>
            </motion.div>

            <div className="grid md:grid-cols-4 gap-8">
              {[
                {
                  step: "01",
                  title: "Report",
                  desc: "Citizen uploads photo via app.",
                  img: "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?w=500&auto=format&fit=crop"
                },
                {
                  step: "02",
                  title: "AI Analyze",
                  desc: "System categorizes & prioritizes.",
                  img: "https://images.unsplash.com/photo-1555949963-aa79dcee981c?w=500&auto=format&fit=crop"
                },
                {
                  step: "03",
                  title: "Log",
                  desc: "Recorded on verified blockchain.",
                  img: "https://images.unsplash.com/photo-1639762681485-074b7f938ba0?w=500&auto=format&fit=crop"
                },
                {
                  step: "04",
                  title: "Resolve",
                  desc: "Official fixes and updates status.",
                  img: "https://images.unsplash.com/photo-1541888946425-d81bb19240f5?w=500&auto=format&fit=crop"
                }
              ].map((step, i) => (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, y: 20 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.2 }}
                  viewport={{ once: true }}
                  className="relative group"
                >
                  <div className="absolute -top-4 -left-4 w-12 h-12 bg-primary text-white rounded-xl flex items-center justify-center font-bold text-xl z-10 shadow-lg">
                    {step.step}
                  </div>
                  <div className="overflow-hidden rounded-2xl mb-6 aspect-square bg-muted relative">
                    <Image
                      src={step.img}
                      alt={step.title}
                      fill
                      className="object-cover transition-transform duration-500 group-hover:scale-110"
                    />
                    <div className="absolute inset-0 bg-black/40 group-hover:bg-black/20 transition-colors" />
                    <div className="absolute bottom-4 left-4 text-white">
                      <h3 className="font-bold text-xl">{step.title}</h3>
                    </div>
                  </div>
                  <p className="text-muted-foreground text-center md:text-left">{step.desc}</p>

                  {i < 3 && (
                    <div className="hidden md:block absolute top-[40%] -right-4 w-8 h-[2px] bg-border" />
                  )}
                </motion.div>
              ))}
            </div>
          </div>
        </section>

        {/* --- Section 6: Impact --- */}
        <section id="impact" className="py-24 bg-primary text-primary-foreground relative overflow-hidden">
          <div className="absolute inset-0 bg-[url('https://www.transparenttextures.com/patterns/cubes.png')] opacity-10" />
          <div className="container mx-auto px-4 md:px-6 relative z-10">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-8 text-center">
              {[
                { label: "Issue Reporting", value: "Capture" },
                { label: "Optional AI Analysis", value: "Review" },
                { label: "Engineer Workflow", value: "Resolve" },
                { label: "Audit Exploration", value: "Inspect" },
              ].map((stat, i) => (
                <motion.div
                  key={i}
                  initial={{ scale: 0.5, opacity: 0 }}
                  whileInView={{ scale: 1, opacity: 1 }}
                  transition={{ delay: i * 0.1, type: "spring" }}
                  viewport={{ once: true }}
                >
                  <div className="text-4xl md:text-6xl font-bold mb-2">{stat.value}</div>
                  <div className="text-primary-foreground/80 font-medium">{stat.label}</div>
                </motion.div>
              ))}
            </div>
          </div>
        </section>

        {/* --- Section 7: Testimonials --- */}
        <section id="testimonials" className="py-24">
          <div className="container mx-auto px-4 md:px-6">
            <h2 className="text-3xl font-bold text-center mb-6">Intended Workflow Roles</h2>
            <p className="text-center text-muted-foreground mb-16">Prototype scenarios, not customer testimonials or endorsements.</p>
            <div className="grid md:grid-cols-3 gap-8">
              {[
                {
                  name: "Issue Reporter",
                  role: "Illustrative role",
                  quote: "Capture a location and image for a civic issue report.",
                  img: "https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=100&auto=format&fit=crop"
                },
                {
                  name: "Ward Engineer",
                  role: "Illustrative role",
                  quote: "Review assignments and provide resolution evidence.",
                  img: "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=100&auto=format&fit=crop"
                },
                {
                  name: "Administrator",
                  role: "Illustrative role",
                  quote: "Inspect aggregate issue and fund records in a dashboard.",
                  img: "https://images.unsplash.com/photo-1580489944761-15a19d654956?w=100&auto=format&fit=crop"
                }
              ].map((t, i) => (
                <motion.div
                  key={i}
                  whileHover={{ y: -5 }}
                  className="bg-card border rounded-xl p-8 shadow-sm"
                >
                  <p className="mb-6 text-muted-foreground italic">"{t.quote}"</p>
                  <div className="flex items-center gap-4">
                    <div className="w-12 h-12 rounded-full overflow-hidden relative">
                      <Image src={t.img} alt={t.name} fill className="object-cover" />
                    </div>
                    <div>
                      <h4 className="font-bold">{t.name}</h4>
                      <p className="text-sm text-muted-foreground">{t.role}</p>
                    </div>
                  </div>
                </motion.div>
              ))}
            </div>
          </div>
        </section>

        {/* --- Section 8: CTA --- */}
        <section className="py-32 relative overflow-hidden">
          <div className="absolute inset-0 bg-gradient-to-r from-blue-600 to-teal-500 z-0" />
          <div className="absolute inset-0 bg-black/20 z-10" />
          <Image
            src="https://images.unsplash.com/photo-1477959858617-67f85cf4f1df?w=1600&auto=format&fit=crop"
            alt="City Background"
            fill
            className="object-cover opacity-20"
          />

          <div className="container mx-auto px-4 text-center relative z-20 text-white">
            <motion.div {...fadeUp}>
              <h2 className="text-4xl md:text-5xl font-bold mb-6">Ready to Transform Your City?</h2>
              <p className="text-xl md:text-2xl text-white/90 mb-10 max-w-2xl mx-auto">
                Explore a local prototype of civic reporting and accountability workflows. No adoption or financial outcomes are claimed.
              </p>
              <div className="flex flex-col sm:flex-row gap-4 justify-center">
                <a href="http://localhost:3000" target="_blank" rel="noopener noreferrer">
                  <Button size="lg" className="h-14 px-10 text-lg bg-white text-primary hover:bg-white/90 border-none">
                    Access Dashboard Now
                  </Button>
                </a>
                <Button size="lg" variant="outline" className="h-14 px-10 text-lg border-white text-white hover:bg-white/10 hover:text-white">
                  Schedule Demo
                </Button>
              </div>
            </motion.div>
          </div>
        </section>

        {/* --- Section 9: Footer --- */}
        <footer className="bg-slate-900 text-slate-200 py-16">
          <div className="container mx-auto px-4 md:px-6">
            <div className="grid md:grid-cols-4 gap-12 mb-12">
              <div className="space-y-4">
                <div className="flex items-center gap-2">
                  <ShieldCheck className="w-6 h-6 text-primary" />
                  <span className="text-xl font-bold text-white">CivicLens</span>
                </div>
                <p className="text-slate-400 text-sm leading-relaxed">
                  Empowering communities with AI and Blockchain for transparent, efficient governance.
                </p>
              </div>

              <div>
                <h4 className="font-bold text-white mb-4">Product</h4>
                <ul className="space-y-2 text-sm text-slate-400">
                  <li><a href="#" className="hover:text-primary">Features</a></li>
                  <li><a href="#" className="hover:text-primary">Integrations</a></li>
                  <li><a href="#" className="hover:text-primary">Pricing</a></li>
                  <li><a href="#" className="hover:text-primary">Case Studies</a></li>
                </ul>
              </div>

              <div>
                <h4 className="font-bold text-white mb-4">Company</h4>
                <ul className="space-y-2 text-sm text-slate-400">
                  <li><a href="#" className="hover:text-primary">About Us</a></li>
                  <li><a href="#" className="hover:text-primary">Careers</a></li>
                  <li><a href="#" className="hover:text-primary">Blog</a></li>
                  <li><a href="#" className="hover:text-primary">Contact</a></li>
                </ul>
              </div>

              <div>
                <h4 className="font-bold text-white mb-4">Legal</h4>
                <ul className="space-y-2 text-sm text-slate-400">
                  <li><a href="#" className="hover:text-primary">Privacy Policy</a></li>
                  <li><a href="#" className="hover:text-primary">Terms of Service</a></li>
                  <li><a href="#" className="hover:text-primary">Cookie Policy</a></li>
                </ul>
              </div>
            </div>

            <div className="border-t border-slate-800 pt-8 flex flex-col md:flex-row justify-between items-center gap-4">
              <p className="text-sm text-slate-500">© 2025 CivicLens. All rights reserved.</p>
              <div className="flex gap-4">
                <a href="#" className="text-slate-400 hover:text-white transition-colors"><Twitter className="w-5 h-5" /></a>
                <a href="#" className="text-slate-400 hover:text-white transition-colors"><Linkedin className="w-5 h-5" /></a>
                <a href="#" className="text-slate-400 hover:text-white transition-colors"><Github className="w-5 h-5" /></a>
              </div>
            </div>
          </div>
        </footer>
      </main>
    </div>
  );
}
