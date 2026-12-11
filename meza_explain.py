"""Explanations for the math bank, built by code from a template per question type (Sebastian, Nov 29).

Sebastian wanted detailed explanations of why the right answer is right and why each wrong answer is wrong, written
once with AI's help and then filled in by code, so new questions never need AI (or API credits). The templates below
were written once (by Claude, in chat) for every family in meza_math.py; each question fills in its own numbers:

    Goal: find the value of 3x + 6 (not just x).          <- from the question itself (the golden rule)
    Key idea: ...                                          <- IDEAS[family], by level where the method changes
    Step 1: ... Step 2: ...                                <- the family's own worked steps, with this question's numbers
    Answer: C (42)
    Why the other choices are wrong:                       <- multiple choice: every wrong choice and the mistake behind it
    Choice A (12): This is the value of x; ...
    Common wrong answers:                                  <- grid-in: the most common wrong values and their mistakes
    Tip: ...                                               <- TIPS[family]

The first line stays the [Domain: ...] tag line that the portal and review.html read.
"""

from __future__ import annotations

import re

# family -> text, or {level: text} when the method changes by level ("all" is the fallback).
IDEAS: dict[str, str | dict[str, str]] = {
    # --- Linear equations in one variable
    "expression_value": {
        "easy": "Solve the given equation for x, then put that value into the expression the question asks about.",
        "medium": "Look at how the expression relates to the given equation. When it is a multiple of the given side "
        "plus or minus a number, scale the whole equation instead of finding x (here x is an awkward fraction).",
        "hard": "Distribute, collect the x-terms on one side and the numbers on the other, solve for x, then put x "
        "into the expression the question asks about.",
    },
    "linear_rate": {
        "easy": "A job done at a constant rate is linear: amount left = starting amount − (rate × hours). Write that "
        "equation and solve for the hours.",
        "medium": "Find the rate first: the amount done between the two readings divided by the time. Then use amount "
        "left = starting amount − (rate × hours) and solve for the hours.",
        "hard": "Use the two readings to find the rate, work back to the starting amount, then find when the amount "
        "left reaches 0.",
    },
    "solve_simple": {
        "easy": "Undo what is being done to the variable: if a number is added to it, subtract that number from both "
        "sides.",
        "medium": "When the variable is subtracted (like 45 − r = 17), subtract the number from both sides and then "
        "fix the sign: −r = −28 means r = 28. Or add r to both sides first.",
    },
    "solve_combine": {
        "easy": "Combine the x-terms first (7x − 3x = 4x), then undo the constant and divide by the combined "
        "coefficient.",
        "medium": "Combine the x-terms first; here the second x-term is bigger, so the combined coefficient is "
        "negative. Undo the constant, then divide by that negative number.",
    },
    "one_solution_cannot": "A linear equation has exactly one solution whenever the x-coefficients on the two sides "
    "are different. The only value of the constant that breaks this is the one that makes the x-coefficients equal "
    "(then there is no solution, or infinitely many), so that is the value it cannot be.",
    "infinite_constant": "An equation has infinitely many solutions when both sides simplify to exactly the same "
    "expression: the x-coefficients match and the constants match.",
    "three_kinds_equation": {
        "easy": "Write every kind in terms of x. If the first kind is m times the second and the second is x, the first "
        "is mx. Add all three kinds and set the sum equal to the total.",
        "medium": "Here x is the FIRST kind, so the second kind is x divided by m. Add all three kinds and set the sum "
        "equal to the total.",
    },
    "payment_equation": "Total = starting amount + (amount of each payment × number of payments). A one-time amount "
    "is added once; a repeated amount is multiplied by how many times it happens.",
    "interpret_parts": {
        "easy": "In an equation built from a story, a number multiplied by the variable is a rate (an amount for each "
        "unit), a number by itself is a one-time amount, and the number after the equals sign is the total.",
        "medium": "A product like 45p is the rate times the number of units, so it stands for the amount for ALL of "
        "those units, not the rate itself.",
    },
    "in_terms_of": "Both sides are built from the same group (like x + 5). Let k stand for the group, rewrite the "
    "equation in k, and solve for k: that is the answer, with no need to find x. (Solving for x and then adding works "
    "too, it just takes longer.)",
    "reciprocal_ratio": {
        "easy": "x/4 and 4/x are reciprocals (one is the other flipped), so if x/4 = 6, then 4/x = 1/6.",
        "medium": "Find x first by multiplying both sides by the denominator, then work out the expression the "
        "question asks for. Flipping alone doesn't work when the numerator is a different number.",
    },
    "same_product": {
        "easy": "The expression the question asks for is already inside the equation: 6(4x) = 72 means 4x = 72 ÷ 6. "
        "There is no need to find x.",
        "medium": "Undo the constant first, then divide by the number outside the parentheses; that gives the group "
        "the question asks for directly.",
    },
    "no_solution_parens": {
        "easy": "An equation like (r − 4)x = 9 has no solution only when the x-coefficient is 0, because then it says "
        "0 = 9, which is never true. So set the coefficient equal to 0.",
        "medium": "With x on both sides, no solution means the x-terms cancel (the x-coefficients are equal) while the "
        "constants are different. So set the x-coefficients equal.",
    },
    "no_solution_k": "Distribute, then compare the two sides. No solution means the x-coefficients are equal, so the "
    "x-terms cancel, but the constants are different, which leaves a false statement (like −6 = 1).",
    "how_many_solutions": "Simplify both sides to the form ax + b. Different x-coefficients: exactly one solution. "
    "Same x-coefficients and different constants: no solution. Same x-coefficients and same constants: infinitely "
    "many solutions. A linear equation never has exactly two solutions.",
    "infinite_two_constants": "Infinitely many solutions means both sides are the same expression. Match the "
    "x-coefficients to find the first constant, then match the constant terms to find the second.",
    "fraction_decimal": {
        "easy": "Undo the equation step by step: subtract the constant, then divide by the decimal coefficient. "
        "(Or multiply every term by 10 first to get rid of the decimals.)",
        "medium": "Multiply every term by the least common denominator to clear the fractions, then solve the "
        "simpler equation.",
        "hard": "Cross multiply: multiply each numerator by the other side's denominator, distribute, and solve.",
    },
    "word_solve": {
        "easy": "Total cost = fixed fee + (cost per unit × number of units). Subtract the fee from the total, then "
        "divide by the cost per unit.",
        "medium": "The perimeter of a rectangle is 2 × length + 2 × width. Write the length in terms of the width, "
        "substitute, and solve; then answer the side the question asks for.",
        "hard": "Call the least integer n. Consecutive integers are n, n + 1, n + 2, ... (consecutive even or odd "
        "integers go up by 2). Add them, set the sum equal to the total, solve, and answer the integer the question "
        "asks for.",
    },
    "which_has_property": "Simplify the shared left side once, then compare it with each choice's right side. No "
    "solution: same x-coefficient, different constant. Infinitely many: same x-coefficient and same constant. Exactly "
    "one: different x-coefficient.",
    # --- Linear functions
    "interpret_models": {
        "medium": "In y = mx + b, m (the number multiplied by x) is the rate: how much y changes for each 1-unit "
        "increase in x. b is the starting value: y when x = 0. A negative m means the amount is decreasing.",
        "hard": "In y = mx + b, m is the rate (the change in y for each 1-unit increase in x) and b is the starting "
        "value (y when x = 0). With two models, also make sure the number belongs to the model the question names.",
    },
    "graph_estimate": {
        "easy": "Find the given value on the horizontal axis, go straight up to the line, then straight across to the "
        "vertical axis and read the value there.",
        "medium": "Find the given value on the horizontal axis, go straight up to the line, then straight across to "
        "the vertical axis and read the value there.",
        "hard": "Here the y-value is given: find it on the vertical axis, go straight across to the line, then "
        "straight down to the horizontal axis and read the value there.",
    },
    "graph_slope": {
        "easy": "The change in y for each additional unit of x is the slope: rise ÷ run between two points on the line. "
        "A line that goes down from left to right means the amount decreases.",
        "medium": "The change in y for each additional unit of x is the slope: rise ÷ run between two points on the "
        "line. A line that goes down from left to right means the amount decreases.",
        "hard": "Find the slope (rise ÷ run) first; the question asks about a block of several units, so multiply the "
        "slope by the size of the block. A line that goes down means the amount decreases.",
    },
    "rate_total_function": "Total earned = rate × total hours. The known day's hours give a fixed amount (rate × those "
    "hours), and x more hours earn rate × x, so f(x) = rate·x + rate·(known hours), which is the same as "
    "rate(x + known hours).",
    "intercept_meaning": "The y-intercept is the value when x = 0 (the starting amount). The x-intercept is the value "
    "of x when y = 0 (when the amount runs out). Answer with the intercept the question names.",
    "two_points_function": "The slope of a linear function is (change in output) ÷ (change in input) between the two "
    "given points. Then put one point into f(x) = mx + b to find b.",
    "intercept_from_slope": "Write the line as y = mx + b. The y-intercept gives b directly (or the x-intercept lets "
    "you find b). The x-intercept is where y = 0, so solve 0 = mx + b.",
    "cost_function": {
        "easy": "Cost = one-time fee + (monthly charge × number of months), so the monthly charge is multiplied by "
        "the variable and the fee is added on its own.",
        "medium": "When x counts the hours AFTER the first ones, the cost of the first hours is a fixed amount (the "
        "y-intercept) and each extra hour adds the second rate.",
        "hard": "When x is the TOTAL number of hours, the extra hours are x minus the first hours: cost = (cost of the "
        "first hours) + rate × (x − first hours). Distribute and simplify to match the choices.",
    },
    "function_change": "For a linear function, the change in the output is the slope times the change in the input. "
    "Constants that are added (like + 32 or + 273.15) don't change the difference, because they cancel.",
    "table_equation": "Find the slope as (change in y) ÷ (change in x) between two rows, being careful when x goes up "
    "by more than 1. Then use one row to find the y-intercept, which equals a table's y-value only when that row has "
    "x = 0.",
    "table_mb": "m is the slope: the change in f(x) divided by the change in x between two rows. b is f(0): once you "
    "know m, put one row into f(x) = mx + b and solve for b.",
    "table_shift": {
        "medium": "Adding a number outside the function, g(x) = f(x) + c, moves every output up by c (down if c is "
        "negative): the slope stays the same and the y-intercept changes by c.",
        "hard": "A change inside the function, g(x) = f(x − c), shifts the graph sideways. Replace x with (x − c) in "
        "f's equation and distribute: the slope stays the same, but slope × c comes off the y-intercept.",
    },
    "sum_functions": "To add (or subtract) two linear functions, combine like terms: the x-terms combine into the new "
    "slope and the constants combine into the new y-intercept. For the x-intercept, set h(x) = 0 and solve.",
    "graph_which_equation": {
        "easy": "Read the y-intercept where the line crosses the y-axis, and the slope as rise ÷ run between two grid "
        "points on the line. A line that falls from left to right has a negative slope.",
        "medium": "Read the y-intercept where the line crosses the y-axis, and the slope as rise ÷ run between two grid "
        "points on the line (here a fraction). A line that falls from left to right has a negative slope.",
        "hard": "Read the y-intercept and the slope (rise ÷ run) from the graph, then solve each choice for y to see "
        "which one has that slope and that y-intercept.",
    },
    "evaluate_function": {
        "easy": "f(6) means: replace every x with 6 and compute.",
        "medium": "f(k) = 31 means the OUTPUT is 31: set the expression equal to 31 and solve for k.",
        "hard": "Use f(3) = 19 to find the constant c first, then evaluate the function at the new input.",
    },
    "unit_conversion_function": "Build the function in the original unit first (start + rate × weeks), then convert "
    "the WHOLE thing: dividing every term by 12 turns inches into feet.",
    "two_lines_graph": {
        "medium": "Two quantities are equal where their lines cross: read the x-value of the intersection point.",
        "hard": "Find each line's slope (rise ÷ run), then subtract: the difference of the slopes is how much more one "
        "grows for each unit of x. Multiply by the length of the period if the question asks about several units.",
    },
    # --- Linear equations in two variables
    "two_var_equation": {
        "easy": "Each item's price times how many were sold gives the money from that item; add the two and set the "
        "sum equal to the total.",
        "medium": "'At least' means ≥ (it can equal the limit or be more) and 'at most' means ≤ (it can equal the "
        "limit or be less).",
        "hard": "Put everything in the same unit first: convert the limit (for example pounds to ounces) before "
        "writing the equation.",
    },
    "table_for_equation": {
        "easy": "Put each x-value of a table into the equation; the right table gives exactly the matching y-value in "
        "every row. One row that fails rules a table out.",
        "medium": "Put each x-value of a table into the equation; the right table gives exactly the matching y-value in "
        "every row. One row that fails rules a table out.",
        "hard": "Solve the equation for y first (or put each x into the equation and solve for y). The right table "
        "matches in every row.",
    },
    "tradeoff": {
        "easy": "In ax + by = total, each extra unit of x costs a, and that money has to come out of y, which costs b "
        "per unit. So k more of x means (a × k) ÷ b fewer of y.",
        "medium": "Going the other way: k fewer of y frees up b × k, which buys (b × k) ÷ a more of x.",
        "hard": "Per single unit: one more x uses a, which is a ÷ b units of y. So y goes down by a ÷ b for each x.",
    },
    "slope_point_line": {
        "easy": "With the slope m, write y = mx + b, then put the point into the equation to find b.",
        "medium": "With the slope m, write y = mx + b, then put the point into the equation to find b (watch the signs "
        "with negative coordinates).",
        "hard": "Parallel lines have the same slope. Solve the given line for y to get its slope, then put the point "
        "into y = mx + b to find b.",
    },
    "isosceles_perimeter": {
        "easy": "The perimeter is the sum of all three sides: two equal sides of length x and a third side of length "
        "y, so 2x + y = perimeter.",
        "medium": "The perimeter is the sum of all three sides (2x + y), and every length must be in the same unit, so "
        "convert the perimeter from feet to inches (× 12) first.",
        "hard": "The perimeter is the sum of all three sides, all in the same unit. The third side is in feet, so in "
        "inches it is 12y: 2x + 12y = perimeter.",
    },
    "perpendicular_vertical": {
        "easy": "A vertical line (x = number) is perpendicular to every horizontal line, and horizontal lines have "
        "slope 0. A horizontal line (y = number) is perpendicular to vertical lines, whose slope is undefined.",
        "medium": "A line perpendicular to a vertical line is horizontal, so its equation is y = (the point's "
        "y-coordinate). A line perpendicular to a horizontal line is vertical: x = (the point's x-coordinate).",
    },
    "interpret_coefficients": "In ax + by = total, a and b are what ONE unit of each thing contributes (a price, a "
    "weight, a time), and the total is what everything adds up to. A point like (20, 0) is the case where y is 0, so "
    "all of the total comes from x.",
    "perpendicular_lines": {
        "easy": "Perpendicular lines have slopes that are negative reciprocals: flip the fraction and change the sign "
        "(2 becomes −1/2).",
        "medium": "Perpendicular slopes are negative reciprocals (flip and change the sign). Then put the given point "
        "into y = mx + b to find b.",
        "hard": "Solve the given standard form equation for y to get its slope, then take the negative reciprocal "
        "(flip and change the sign) and use the point to find b.",
    },
    "table_unknowns": {
        "easy": "In a linear relationship, y changes by the same amount every time x goes up by the same amount. Find "
        "that change from two known rows, then use it to fill in k.",
        "medium": "Find the rate (change in y ÷ change in x) from two known rows, then multiply it by the actual "
        "change in x to reach k (the steps aren't even here).",
        "hard": "Find the rate (change in y ÷ change in x) from the known rows, then multiply it by the actual change "
        "in x to reach k. k is not necessarily halfway, because the x-values aren't evenly spaced.",
    },
    # --- Systems of two linear equations
    "system_which_property": "Compare each second equation with the first. No solution: same x- and y-coefficients "
    "(or a multiple of them) but a constant that doesn't match, so the lines are parallel. Infinitely many: the whole "
    "equation is a multiple of the first, so it is the same line. Exactly one: the coefficients aren't proportional, "
    "so the lines cross.",
    "system_coordinate": {
        "easy": "Substitute the expression for one variable into the other equation and solve; then answer the "
        "variable the question asks for.",
        "medium": "Add (or subtract) the two equations so one variable cancels, solve, and answer the variable or "
        "expression the question asks for.",
        "hard": "Multiply one or both equations so one variable's coefficients match, then add or subtract to cancel "
        "it. Sometimes the expression asked for comes straight from adding the equations.",
    },
    "system_cancel_letters": "When the same letter term appears in both equations, add or subtract the equations so it "
    "cancels; the constant terms with letters cancel too, leaving a plain equation in x. Then substitute back to "
    "find y.",
    "system_constant_r": "No solution: the x- and y-coefficients are proportional (parallel lines) but the constants "
    "aren't. Infinitely many: everything, constants included, is proportional (the same line). Find the multiplier "
    "from the coefficients you know, then apply it.",
    "system_solve_pair": {
        "easy": "The solution is the point where the lines cross. (Or add the equations so y cancels, solve for x, "
        "and substitute back.)",
        "medium": "Multiply one equation so a variable cancels when you add or subtract, solve, then substitute back "
        "to find the other variable.",
        "hard": "Clear any fractions, then eliminate one variable by multiplying and adding or subtracting; substitute "
        "back to find the other one.",
    },
    "system_word_setup": "One equation counts the things (x + y = total number). The other adds up their values: each "
    "price (or percent, written as a decimal) times its count, equal to the total value.",
    "system_graph_equations": {
        "easy": "Read each line's y-intercept and slope from the graph, write y = mx + b for both, and find the choice "
        "with both equations.",
        "medium": "Read each line's starting value (y-intercept) and rate (slope) from the graph, write y = mx + b for "
        "both, and find the choice with both equations.",
        "hard": "Two systems have the same solution when their lines cross at the same point. Read where the graphed "
        "lines cross, then find the choice whose equations are both true at that point.",
    },
    "system_times_more": "Turn each sentence into an equation: 'three times as many' means a = 3b; '40 more' means "
    "a − b = 40 (a total means a + b = total). Substitute the first into the second and solve.",
    # --- Linear inequalities
    "ineq_max_word": {
        "easy": "Fixed cost + (cost per item × items) ≤ budget. Solve for the number of items and round DOWN, because "
        "going over the budget isn't allowed.",
        "medium": "For an 'at least' goal, solve the inequality and round UP, because the goal has to be reached.",
        "hard": "Put in the known number of one item first, then solve for the other and round so you stay within the "
        "limit.",
    },
    "ineq_setup": {
        "easy": "Fixed part + (rate × x) compared with the limit: 'at most' is ≤ and 'at least' is ≥.",
        "medium": "Fixed part + (rate × x) compared with the limit: 'at most' is ≤, 'at least' is ≥, 'more than' is >, "
        "and 'less than' is <.",
        "hard": "A range like 'at least 400 and at most 750' becomes one compound inequality: 400 ≤ (fixed part + rate "
        "× x) ≤ 750.",
    },
    "ineq_graph": {
        "easy": "A solid boundary line is included (≤ or ≥); a dashed one is not (< or >). Shading above the line means "
        "y is greater; shading below means y is less.",
        "medium": "Read the boundary's slope and y-intercept. Solid line: ≤ or ≥; dashed: < or >. Shading above the "
        "line means y is greater; below means y is less.",
        "hard": "Solve each choice for y first. Dividing by a negative y-coefficient flips the inequality sign. Then "
        "match the boundary, solid or dashed, and the side that is shaded.",
    },
    "ineq_system_points": "A solution has to satisfy BOTH inequalities. Put each point into each inequality; a point "
    "exactly on a dashed boundary is not a solution, because < and > don't include equal.",
    "ineq_fence_range": {
        "medium": "Fencing goes around all four sides: 2 × (the known side) + 2x can be at most the fencing. Solve for "
        "x, and remember a length has to be positive.",
        "hard": "Two limits: the fencing (2 × the known side + 2x is at most the fencing) and the area (the known side "
        "× x meets the area limit). The possible lengths satisfy both.",
    },
    "intercepts_std": {
        "easy": "The x-intercept is where y = 0: put 0 in for y and solve for x.",
        "medium": "The y-intercept is where x = 0: put 0 in for x and solve for y (careful with a negative "
        "y-coefficient).",
        "hard": "An x-intercept at (6, 0) means x = 6 and y = 0 make the equation true: put them in and solve for k.",
    },
    "point_on_line": {
        "easy": "A point is on a line when its coordinates make the equation true. Put each choice's x and y into the "
        "equation.",
        "medium": "A point is on a line when its coordinates make the equation true. Put each choice's x and y into the "
        "equation.",
        "hard": "The point is on the line, so its coordinates make the equation true: put in the known coordinate and "
        "solve for k.",
    },
    "line_two_points": {
        "easy": "Slope = (change in y) ÷ (change in x) between the two points; then put one point into y = mx + b to "
        "find b.",
        "medium": "Slope = (change in y) ÷ (change in x) between the two points (watch the negative signs); then put "
        "one point into y = mx + b to find b.",
        "hard": "Find the slope from the two points, then put one point into y = mx + b. The question only asks for b, "
        "the y-intercept.",
    },
    "parallel_lines": {
        "easy": "Parallel lines have the same slope (and different y-intercepts). Match the given line's slope.",
        "medium": "Parallel lines have the same slope. Solve the given standard form equation for y to find its slope, "
        "then match it.",
        "hard": "Two lines in standard form are parallel when their x- and y-coefficients are in the same ratio (one "
        "pair is a multiple of the other) and the constants aren't.",
    },
    "ineq_system_graph": {
        "easy": "Solutions to the system are in the region where both shadings overlap (the darkest part). Points on a "
        "solid boundary count; points on a dashed boundary don't.",
        "medium": "Solutions to the system are in the region where both shadings overlap. Points on a solid boundary "
        "count; points on a dashed boundary don't.",
        "hard": "Read each boundary's slope and y-intercept, then match solid or dashed (≤/≥ or </>) and the side that "
        "is shaded (above: greater; below: less).",
    },
    # --- Advanced Math (meza_advmath.py)
    "rectangle_model": {
        "easy": "Name each part of the function. The variable is one side; a number times it is the other side (when "
        "one side is that many times the other). Their product is the area.",
        "medium": "Name each part of the function. Read which side the variable stands for, then what multiplying it "
        "gives; a sum of sides is a perimeter, and 2 times a side counts that side twice.",
        "hard": "The variable is the width, so 'the width plus a number' is the length. A number added to a side means "
        "'that many units more,' not 'that many times.'",
    },
    "exp_percent": "In a(b)^x, b is the growth factor: each time the exponent goes up by 1, the value is multiplied "
    "by b, an increase of (b − 1) × 100 percent. Find how much the exponent goes up, then multiply by b that many "
    "times.",
    "exp_crossings": "a(b)^x with a > 0 and b > 0 is always positive and only rises (b > 1) or only falls (b < 1). A "
    "number added or subtracted outside moves the whole curve up or down, so it crosses the x-axis once if the shift "
    "moves it across, and never if the shift moves it away.",
    "integer_pair": "Turn each sentence into an equation, substitute the relationship into the other equation, and "
    "solve. With a product you get a quadratic: keep the solution that is a positive integer, then answer exactly what "
    "the question asks for.",
    "scaled_input": {
        "easy": "Replace every x with the input in parentheses, then simplify. The constant letter stays as it is.",
        "medium": "Find each function value separately (replace x with the input), then add or subtract. f(a) + f(b) "
        "is not f(a + b).",
        "hard": "Find each function value in terms of the constant, then divide. When every term has the same power of "
        "the constant, it cancels and leaves a number.",
    },    "exp_word_model": {
        "easy": "Growth or decay by r% each time: y = (starting amount)(1 + r)^x for growth, (1 − r)^x for decay, with "
        "r as a decimal. The exponent counts how many times the change happens.",
        "medium": "The base comes from the percent (1 + r or 1 − r). The exponent must count the number of changes: x/k "
        "when the change happens once every k units, and x/12 when x is in months but the rate is per year.",
        "hard": "Multiply by the base once for every period that passes. Count the periods first (time ÷ length of one "
        "period), then raise the base to that power.",
    },
    "graph_intercept_meaning": {
        "easy": "The y-intercept is the point where x = 0, the start. Its y-value is the starting amount.",
        "medium": "A point (x, y) on the graph means: at time x, the amount is y. Read which axis is which.",
        "hard": "Two points one unit apart give the growth factor (second y ÷ first y); the percent change is the "
        "factor minus 1, as a percent.",
    },
    "graph_point_meaning": "Read the point as (x, y) using the axis titles: x is the input (time or distance), y is the "
    "output (height). Then say where the point is on the graph: the start (x = 0), the top (the maximum), or where the "
    "height is 0.",
    "table_combo": "First find the linear function from the table: slope from two rows, then the y-intercept. Then "
    "build the new function from it piece by piece; its y-intercept is its value at x = 0.",
    "quad_letter_intercept": {
        "easy": "A parabola is symmetric about its vertex line x = h, so the two x-intercepts are the same distance "
        "from h, on opposite sides.",
        "medium": "The two x-intercepts of ax² + bx + c add to −b/a (they are also equally far from the vertex line "
        "x = −b/(2a)).",
        "hard": "Use what doesn't depend on the unknown constant: the x-intercepts add to −b/a; and the y-intercept is "
        "f(0), which you can get from the factored form a(x − r)(x − s).",
    },
    "translate_function": {
        "easy": "Up or down changes the number outside (K tells the truth). Left or right changes the number inside the "
        "parentheses, the opposite way (H lies).",
        "medium": "Moving the graph up or down adds or subtracts that amount from the whole function, so only the "
        "constant term changes.",
        "hard": "Moving the graph left by d replaces every x with x + d (right: x − d). Replace every x, then multiply "
        "out and combine like terms.",
    },
    "func_extreme": {
        "easy": "A squared term is never negative and is 0 at the vertex, so the constant is the maximum or minimum.",
        "medium": "The vertex is halfway between the zeros of the product; plug that x in to get the value.",
        "hard": "Let u stand for the repeated group (like x − 4). Then it is a plain quadratic in u: its vertex is at "
        "u = −b/(2a); plug that in.",
    },
    "func_y_intercept": "The y-intercept is where x = 0. Put 0 in for every x and simplify carefully: signs inside "
    "parentheses, powers before multiplying, and exponents that are not 0.",    "revenue_max": {
        "easy": "Revenue that rises and then falls is a downward parabola; its vertex (price, revenue) is the best price "
        "and the most money.",
        "medium": "The best price is the x-value of the vertex, x = −b/(2a); the most money is R at that price.",
        "hard": "Revenue = price × number sold. Build R(x) = x(N − kx), then use its vertex: halfway between the two "
        "prices that make R = 0.",
    },
    "func_in_equation": "Solve the equation for f(x) first (undo the added number, then divide), so f(x) is by itself. "
    "Then find its maximum or minimum from the vertex.",
    "model_feature_meaning": "Match each feature to its meaning: the y-intercept is the output when the input is 0 (the "
    "start); the vertex's y-value is the greatest or least output; its x-value is the input where that happens; an "
    "x-intercept is where the output is 0.",
    "vertex_meaning": "Find the vertex (read it from vertex form, go halfway between the zeros, or use −b/(2a)), then "
    "say it in context: the first coordinate is the input, the second is the greatest or least output.",
    "sequence_nth": "Multiplying by the same number each time is exponential: f(n) = (first term)(ratio)^(n − 1). Adding "
    "the same number each time is linear: f(n) = (first term) + (difference)(n − 1). Use n − 1 because the first term "
    "has had no changes yet.",
    "rectangle_area_solve": "Let one side be the variable, write the other side in terms of it, set length × width equal "
    "to the area, and solve (keep the positive solution). Then answer exactly what the question asks for.",
    "exp_letter": {
        "easy": "A percent change r makes the base 1 + r (growth) or 1 − r (decay), with r as a decimal.",
        "medium": "The exponent must go up by 1 each time the change happens: if it happens every k units, the exponent "
        "is t/k.",
        "hard": "Put in the given time and amount, then divide by the base raised to that power to find the starting "
        "amount.",
    },
    "table_to_function": "Check how y changes: the same multiplier each step is exponential, the same difference is "
    "linear, and up-then-down is quadratic. The y-value at x = 0 is the starting value (or constant term). Desmos "
    "regression gives the equation directly.",
    "two_letter_exp": "At x = 0 the power becomes 1 (anything to the 0 is 1), so the y-intercept gives one letter (or "
    "a product of letters). Then use the second fact to find the other letter.",
    "extreme_x_domain": {
        "easy": "In vertex form, the maximum or minimum happens at x = h (watch the sign inside the parentheses).",
        "medium": "The maximum or minimum happens at the vertex: x = −b/(2a), or halfway between the zeros.",
        "hard": "If x is limited to an interval, check where the vertex is. If it's outside the interval, the "
        "extreme is at the endpoint nearest the vertex; the opposite extreme is at the endpoint farther away.",
    },
    "graph_to_table": "Read points where the graph crosses grid intersections, then find the table where every row is "
    "on the graph. One wrong row is enough to rule a table out.",
    "monthly_growth": "Growth of r% a month multiplies by 1 + r each month: after n months the amount is "
    "P(1 + r)^n. The increase is that amount minus the starting amount P.",
    "shift_through_point": "Write the new function: up k adds k outside; right h replaces x with x − h; left h with "
    "x + h. Then put the given point into the new function and solve for the unknown.",    # --- Nonlinear equations in one variable and systems of equations in two variables
    "quad_no_solution_letter": "A quadratic ax² + bx + c = 0 has no real solution exactly when b² − 4ac < 0 (zero gives "
    "one solution, positive gives two). Write that inequality with the letter in it and solve; then pick the least or "
    "greatest integer that fits.",
    "solve_in_terms": "Treat the other letter like a number: clear parentheses or fractions, collect the x-terms on one "
    "side and the rest on the other, then divide. A quadratic may factor with the letter inside each factor.",
    "quad_expression_value": "Look for the expression inside the equation before solving for x: x² by itself, or a "
    "multiple of the x-terms. Solve for that whole piece, then build the expression the question asks for.",
    "quad_formula_root": "When b² − 4ac is not a perfect square, use x = (−b ± √(b² − 4ac))/(2a), simplify the square "
    "root, and divide every term by any common factor. + gives the greater solution when a > 0.",
    "curve_intersection": "Where two graphs intersect, their y-values are equal: set the two functions equal, move "
    "everything to one side, and solve. Plug the x-value back in for the y-coordinate.",
    "system_letter_solution": "A horizontal line y = c touches a parabola once at its vertex; for a slanted line, set the "
    "equations equal and make b² − 4ac = 0 for exactly one solution (< 0 for none).",
    "which_quad_property": "Check b² − 4ac for each equation: positive means two real solutions, zero means exactly one, "
    "negative means none.",
    "factored_solution": "A product is 0 when one of its factors is 0. Set each factor equal to 0 and solve; a factor "
    "like x² + 4 is never 0 for a real x.",
    "abs_equation": "|A| = B (with B ≥ 0) means A = B or A = −B. Get the absolute value by itself first, then solve both "
    "equations and pick the solution the question asks for.",
    "sum_product_solutions": "Move every term to one side to get ax² + bx + c = 0. The solutions add to −b/a and "
    "multiply to c/a, so there is no need to find them.",
    "quad_rearrange_solution": "Multiply out both sides, move everything to one side, and solve the quadratic (factor, "
    "use the formula, or graph both sides in Desmos and read where they meet).",
    "system_graph_choice": "Check each feature: does the parabola open the right way, is its vertex in the right place "
    "(watch the sign inside the parentheses), does the line cross the y-axis at the right number and slant the right way?",
    "graph_f_equals_g": "f(a) = g(a) asks where the two graphs meet: set f(x) = g(x) and solve; a is an x-value of an "
    "intersection point.",
    "factor_out_letter": "Move every term with the letter you want to one side and everything else to the other, factor "
    "that letter out, then divide by what is left in the parentheses.",    # --- Equivalent expressions
    "equiv_expression": {
        "easy": "Distribute each outside term to every term inside its parentheses (a minus sign in front flips every "
        "sign), then combine like terms: the same letters with the same exponents.",
        "medium": "Power of a power: multiply exponents. Dividing the same base: subtract exponents. Numbers in front "
        "are raised to the power and divided like any other numbers.",
        "hard": "To add fractions, use a common denominator: multiply each top by the other fraction's denominator, then "
        "add the tops over the product of the denominators.",
    },
    "factor_letter": {
        "easy": "Factor the quadratic: two numbers that multiply to c and add to b. Each factor x + k gives one possible "
        "k.",
        "medium": "Factor the quadratic (with a ≠ 1, look for two numbers that multiply to a·c and add to b), then match "
        "the factor with the form given.",
        "hard": "(x + p)(x + q) = x² + (p + q)x + pq. The constant fixes pq; list the integer pairs and their sums to "
        "find the greatest or least k = p + q.",
    },
    "identity_constants": "Equal for all values of x means the two sides are the same expression: multiply out, then "
    "match the x² terms, the x-terms, and the constants. (A shortcut for a + b + c is plugging in x = 1.)",
    "poly_subtract": "A minus sign in front of parentheses flips the sign of every term inside (and a number in front "
    "multiplies every term). Then combine like terms.",
    "factor_patterns": "Know the patterns: a² − b² = (a + b)(a − b); (a ± b)² = a² ± 2ab + b²; a³ + b³ = "
    "(a + b)(a² − ab + b²); a³ − b³ = (a − b)(a² + ab + b²).",
    "solve_formula": "Undo the formula step by step, in reverse order, doing the same thing to both sides, until the "
    "letter you want is alone. Undo a square with a square root and a fraction by multiplying.",
    "poly_division": {
        "easy": "x − k is a factor of p(x) exactly when p(k) = 0.",
        "medium": "The remainder when p(x) is divided by x − k is p(k) (or the last number of the synthetic division).",
        "hard": "Synthetic division: list every coefficient (0 for a missing power), bring down, multiply by k, add; the "
        "bottom row is the quotient, one degree lower, and the last number is the remainder.",
    },
}

TIPS: dict[str, str | dict[str, str]] = {
    "expression_value": "Golden rule: the question asks for the expression, not x. Circle what it asks for before "
    "you start.",
    "linear_rate": "Underline the time words: 'after starting' counts from the beginning; 'how many more hours' counts "
    "from the last reading.",
    "solve_simple": "Check by putting your answer back into the original equation.",
    "solve_combine": "Each term keeps the sign in front of it when you combine.",
    "one_solution_cannot": "Distribute first so you can compare the whole x-coefficient on each side.",
    "infinite_constant": "Simplify each side completely before comparing. In Desmos, the two sides graph as the same "
    "line.",
    "three_kinds_equation": "Test your equation with real numbers that fit the story.",
    "payment_equation": "Ask what each number counts: once, or once per payment?",
    "interpret_parts": "Read the units: (dollars per pound) × (pounds) = dollars for all the pounds.",
    "in_terms_of": "Golden rule: the question asks for the group, not x.",
    "reciprocal_ratio": "If you solved for x, don't stop: the question asks for a different expression.",
    "same_product": "Golden rule: find what is asked for (the group), not x.",
    "no_solution_parens": "No solution = same slope, different y-intercept: two parallel lines in Desmos.",
    "no_solution_k": "No solution = same slope, different y-intercept: two parallel lines in Desmos.",
    "how_many_solutions": "In Desmos, graph each side as its own line: crossing lines (one solution), parallel lines "
    "(none), or the same line (infinitely many).",
    "infinite_two_constants": "Write the simplified left side right above the right side and match them term by "
    "term.",
    "fraction_decimal": {
        "easy": "Multiplying every term by 10 turns 0.4x + 1.2 = 3.6 into 4x + 12 = 36.",
        "medium": "Every term gets multiplied by the denominator, including the terms without fractions.",
        "hard": "Put parentheses around each numerator before you multiply, so the whole numerator gets distributed.",
    },
    "word_solve": {
        "easy": "Check: fee + (rate × your answer) should equal the total.",
        "medium": "Draw the rectangle and label all four sides.",
        "hard": "Golden rule: least or greatest? Re-read the question before you answer.",
    },
    "which_has_property": "Simplify the left side once; then you only need to compare coefficients for each choice.",
    "interpret_models": "Say the units out loud: '2.5 centimeters per week' tells you it is a rate.",
    "graph_estimate": "Check the scale of each axis before reading: one grid line may be worth 2, 5, or 10.",
    "graph_slope": "Pick two points exactly on grid intersections so the reading is exact.",
    "rate_total_function": "Test x = 0: the function should give just the known day's earnings.",
    "intercept_meaning": "x-intercept: set y = 0. y-intercept: set x = 0.",
    "two_points_function": "Subtract in the same order on the top and the bottom of the slope fraction.",
    "intercept_from_slope": "Intercepts are points: the x-intercept has y = 0, and the y-intercept has x = 0.",
    "cost_function": "Test a value: put in a number of hours (or months) and compare with the story.",
    "function_change": "Find the slope (the number multiplied by the input) and multiply it by the change.",
    "table_equation": "Check your equation with a second row of the table.",
    "table_mb": "Check your m and b with a second row of the table.",
    "table_shift": "First write f(x) = mx + b from the table, then build g from it.",
    "sum_functions": "With f(x) − g(x), subtract EVERY term of g, including its constant.",
    "graph_which_equation": "Use points exactly at grid intersections to find the slope.",
    "evaluate_function": "f(6) gives you an input; f(k) = 31 gives you an output. Know which one you have.",
    "unit_conversion_function": "Both the starting value and the rate have to be converted.",
    "two_lines_graph": "Use the key to tell which line is which.",
    "two_var_equation": "Check that each term has the same units: dollars + dollars = dollars.",
    "table_for_equation": "Check every row, not just the first: wrong tables often match one row.",
    "tradeoff": "Think in money: how much money moves, then how many units that money buys.",
    "slope_point_line": "Check: the point should make your equation true.",
    "isosceles_perimeter": "Isosceles means two sides are equal, so x counts twice.",
    "perpendicular_vertical": "Picture it: x = number is a vertical line; y = number is a horizontal line.",
    "interpret_coefficients": "Read each term as (amount per unit) × (number of units).",
    "perpendicular_lines": "Check: perpendicular slopes multiply to −1.",
    "table_unknowns": "Rate = change in y ÷ change in x. Use the real change in x, not the number of rows.",
    "system_which_property": "Graph the choices in Desmos: parallel lines, the same line, or crossing lines.",
    "system_coordinate": "Golden rule: does the question ask for x or y? In Desmos, graph both equations and click "
    "the intersection.",
    "system_cancel_letters": "Line up like terms in columns before you add or subtract.",
    "system_constant_r": "Find the scale factor between the two equations first.",
    "system_solve_pair": "Check: the right pair makes BOTH equations true. In Desmos, graph both and click the "
    "intersection.",
    "system_word_setup": "Percents become decimals: 30% = 0.3.",
    "system_graph_equations": "Check the crossing point in both equations of your choice.",
    "system_times_more": "Golden rule: which group does the question ask about?",
    "ineq_max_word": "Check your answer and the next whole number: the answer should work, the next one shouldn't.",
    "ineq_setup": "'At most' = no more than = ≤. 'At least' = no less than = ≥.",
    "ineq_graph": "Test a point in the shaded region, such as (0, 0) if it is shaded.",
    "ineq_system_points": "For < and >, equal is not enough: a point on a dashed line doesn't count.",
    "ineq_fence_range": "Watch whether the limit says 'at least' (≥) or 'more than' (>).",
    "intercepts_std": "Write intercepts as points: (x, 0) or (0, y).",
    "point_on_line": "Keep the order: (x, y), x first.",
    "line_two_points": "Subtract in the same order in the top and the bottom.",
    "parallel_lines": "Parallel means the same slope; perpendicular means the negative reciprocal slope.",
    "ineq_system_graph": "Test the point in both inequalities.",
    "rectangle_model": "Label each piece on the problem: write 'width' under the variable and 'length' under the "
    "other factor before reading the choices.",
    "exp_percent": "Plug in: compare f at two inputs that differ by the given amount (f(6) ÷ f(0) in Desmos) and "
    "subtract 1.",
    "exp_crossings": "Pick numbers that fit the conditions (like a = 10, b = 1, c = 3), graph it in Desmos, and count.",
    "integer_pair": "Desmos: graph xy = the product and the relationship as a line, and read the point where both are "
    "positive.",
    "scaled_input": "Check with a number: let the constant be 1, work out each side, and compare with the choices.",    "exp_word_model": "Check the first step: after one period the amount should be the start times the base.",
    "graph_intercept_meaning": "Say the point out loud with units: 'at x hours, there are y bacteria.'",
    "graph_point_meaning": "Find the point on the graph: top = maximum, left edge (x = 0) = start, on the x-axis = ground.",
    "table_combo": "Desmos: type the table, use a regression y₁ ~ mx₁ + b, then define the new function and find its "
    "value at 0.",
    "quad_letter_intercept": "Graph it in Desmos (use any value for a missing constant that fits the given point).",
    "translate_function": "Check in Desmos: graph f and your answer; the answer should be the same curve, moved.",
    "func_extreme": "Graph it in Desmos and click the vertex.",
    "func_y_intercept": "Graph it in Desmos and click where it crosses the y-axis.",    "revenue_max": "Golden rule: does it ask for the price or for the money? They are the two coordinates of the vertex.",
    "func_in_equation": "Get f(x) alone before finding the vertex, or graph the solved f(x) in Desmos.",
    "model_feature_meaning": "Say each feature with its units: input units for an x-value, output units for a y-value.",
    "vertex_meaning": "Graph it in Desmos, click the vertex, then put both numbers into the sentence with their units.",
    "sequence_nth": "Check your choice: f(1) must equal the first term, and f(2) the second.",
    "rectangle_area_solve": "Desmos: graph y = (one side)(other side) and y = the area; the x-value where they meet is "
    "the side.",
    "exp_letter": "Plug numbers in: after one period, the amount should change by exactly the percent given.",
    "table_to_function": "Desmos: type the table, then y₁ ~ ab^x₁ (exponential) or y₁ ~ ax₁² + bx₁ + c (quadratic).",
    "two_letter_exp": "Start with the y-intercept: put x = 0 into the function first.",
    "extreme_x_domain": "Graph it in Desmos with the domain {a ≤ x ≤ b} after the function, and look at both ends.",
    "graph_to_table": "Test one row at a time and cross out a table as soon as one row is off the graph.",
    "monthly_growth": "Golden rule: 'how much did it increase' means subtract the starting amount.",
    "shift_through_point": "Check: put the point into your new function; both sides should match.",    "quad_no_solution_letter": "Check your answer and the next integer over: one should give no solution, the other not.",
    "solve_in_terms": "Check: let the other letter be 1, solve for x, and compare with the choices.",
    "quad_expression_value": "Golden rule: the question asks for the expression, not x.",
    "quad_formula_root": "Desmos: graph y = (left side) and read the x-intercepts, then compare decimals with the choices.",
    "curve_intersection": "Desmos: graph both functions and click the intersection points.",
    "system_letter_solution": "Desmos: add a slider for the letter and move it until the graphs just touch.",
    "which_quad_property": "Desmos: graph each one; no x-intercepts means no real solutions, touching once means one.",
    "factored_solution": "Watch a number in front of x: 2x − 5 = 0 gives x = 5/2, not 5.",
    "abs_equation": "Check both answers in the original equation; an absolute value can't equal a negative number.",
    "sum_product_solutions": "Move every term to one side before using −b/a or c/a.",
    "quad_rearrange_solution": "Desmos: type the whole equation; it draws a vertical line at each solution.",
    "system_graph_choice": "Cross out a graph as soon as one feature is wrong.",
    "graph_f_equals_g": "Desmos: graph both and click where they cross.",
    "factor_out_letter": "Check: pick numbers for the other letters, solve, and test each choice.",    "equiv_expression": "Desmos check: graph the original and a choice; equivalent expressions give the same graph.",
    "factor_letter": "Desmos: graph the quadratic; a factor x + k means a zero at x = −k.",
    "identity_constants": "Plug in easy values of x (0 and 1) on both sides to get quick equations for the letters.",
    "poly_subtract": "Rewrite the subtraction as adding the opposite of every term before combining.",
    "factor_patterns": "Check by multiplying your answer back out.",
    "solve_formula": "Check: pick numbers, find the letter from the formula, and test each choice.",
    "poly_division": "Desmos: graph p(x); it crosses the x-axis at x = k exactly when x − k is a factor.",
}


def _pick(table: dict, family: str, level: str) -> str:
    v = table.get(family, "")
    if isinstance(v, dict):
        return v.get(level) or v.get("all") or next(iter(v.values()))
    return v


def goal(stem: str) -> str:
    """The golden rule: say exactly what the question asks for. Empty when the stem isn't a 'what is ...' question."""
    m = re.search(r"what is the value of (.+?)\?", stem, re.I)
    if m:
        target = m.group(1).strip()
        var = re.fullmatch(r"[a-z]", target)
        single = re.findall(r"(?<![A-Za-z])([a-z])(?![A-Za-z(])", target)
        note = f" (not just {single[0]})" if not var and len(set(single)) == 1 else ""
        return f"Find the value of {target}{note}."
    m = re.search(r"what (?:is|are) the (.+?)\?", stem, re.I)
    if m:
        return f"Find the {m.group(1).strip()}."
    m = re.search(r"what value of ([a-z]) (.+?)\?", stem, re.I)
    if m:
        rest = m.group(2).strip()
        sys_ = re.match(r"does the (\w+) have (.+)", rest)
        if sys_:  # "For what value of r does the system have no solution?"
            return f"Find the value of {m.group(1)} for which the {sys_.group(1)} has {sys_.group(2)}."
        return f"Find the value of {m.group(1)} that {rest}."
    m = re.search(r"What does (.+?) represent in this (\w+)\?", stem)
    if m:
        return f"Find what {m.group(1)} represents in this {m.group(2)}."
    if re.search(r"What is an equation of the line shown\?", stem):
        return "Find an equation of the line shown."
    if re.search(r"represents the solutions to which inequality\?", stem):
        return "Find the inequality whose solutions are the shaded region."
    if re.search(r"How many solutions does the given equation have\?", stem):
        return "Find how many solutions the equation has."
    # "How many hours after starting will Sofia have ...?" -> "Find how many hours after starting Sofia will have ..."
    aux = r"(will|can|could|must|should|does|do|did|is|are|was|were)"
    m = re.search(rf"[Hh]ow many ([^?]+?) {aux} ((?:the |plant |tank |account )?[A-Za-z]+(?:'s [a-z]+| [A-Z])?) ([^?]+)\?", stem)
    if m:
        verb = {"does": "", "do": "", "did": ""}.get(m.group(2), m.group(2) + " ")
        rest = m.group(4).strip()
        if not verb:  # "does plant A grow" -> "plant A grows" reads oddly; keep the question's own words instead
            return f"Answer exactly what it asks: how many {m.group(1)} {m.group(2)} {m.group(3)} {rest}?"
        return f"Find how many {m.group(1)} {m.group(3)} {verb}{rest}."
    m = re.search(r"[Hh]ow many ([^?]+)\?", stem)
    if m:
        return f"Answer exactly what it asks: how many {m.group(1).strip()}?"
    # "Which equation defines the line?" -> "Find which equation defines the line." (NOT / CANNOT stay in capitals)
    m = re.search(r"(?:^|[.?!,]\s+)([Ww]hich [^?]+)\?", stem)
    if m:
        return f"Find {m.group(1)[0].lower()}{m.group(1)[1:]}."
    # Any other question ("At what price ...?", "By how much ...?"): repeat it, so the goal is still in front of them.
    m = re.search(r"(?:^|[.!?]\s+)([A-Z][^.!?]*\?)\s*$", stem)
    if m:
        return f"Answer exactly what it asks: {m.group(1)[0].lower()}{m.group(1)[1:]}"
    return ""


def _sentence(why: str) -> str:
    why = why.strip().rstrip(".")
    return why[:1].upper() + why[1:] + "."


def build(item, show_value) -> str:
    """The full explanation for a MathItem. show_value formats a numeric value the way the question shows it."""
    lines = [f"[Domain: {item.domain}] [Skill: {item.skill}] [Difficulty: {item.level.title()}] [Subject: Math]"]
    g = goal(item.stem)
    if g:
        lines.append(f"Goal: {g}")
    idea = _pick(IDEAS, item.family, item.level)
    if idea:
        lines.append(f"Key idea: {idea}")
    for n, step in enumerate(item.steps, start=1):
        lines.append(f"Step {n}: {step}")
    if item.fmt == "mcq":
        key = item.choices[item.key]
        lines.append(f"Answer: {item.key}" + ("" if "\n" in key or "|" in key or len(key) > 70 else f" ({key})"))
        wrong = [(k, t) for k, t in item.choices.items() if k != item.key]
        if wrong:
            lines.append("Why the other choices are wrong:")
        for k, text in wrong:
            why = next((w for v, w in item.mistakes if (v if item.key_text else show_value(v)) == text), "")
            label = f"Choice {k}" if item.key_text or "\n" in text else f"Choice {k} ({text})"
            lines.append(f"{label}: {_sentence(why)}" if why else f"{label}: This doesn't match the work above.")
    else:
        lines.append(f"Answer: {show_value(item.answer)}")
        seen, common = {item.answer}, []
        for value, why in item.mistakes:
            if value not in seen and len(common) < 3:
                seen.add(value)
                common.append((value, why))
        if common:
            lines.append("Common wrong answers:")
            for value, why in common:
                lines.append(f"{show_value(value)}: {_sentence(why)}")
    tip = _pick(TIPS, item.family, item.level)
    if tip:
        lines.append(f"Tip: {tip}")
    return "\n".join(lines)
