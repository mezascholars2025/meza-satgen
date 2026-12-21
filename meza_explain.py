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
    },
    "exp_word_model": {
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
    "parentheses, powers before multiplying, and exponents that are not 0.",
    "revenue_max": {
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
    "x + h. Then put the given point into the new function and solve for the unknown.",  # --- Nonlinear equations in one variable and systems of equations in two variables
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
    "that letter out, then divide by what is left in the parentheses.",  # --- Equivalent expressions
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
    # --- Problem-Solving and Data Analysis (meza_psda.py): Ratios, rates, proportional relationships, and units
    "unit_convert": {
        "easy": "Decide whether the new unit is smaller or bigger. A smaller unit means more of them, so multiply by "
        "the conversion number; a bigger unit means fewer, so divide.",
        "medium": "Convert one step at a time and write the units after every step (hours to minutes to seconds). For "
        "a rate, change the amount and the time separately; for an area, square the conversion number.",
        "hard": "Chain the facts so the units cancel, and check whether each step multiplies or divides. Square units "
        "need the factor squared (1 yard = 3 feet, so 1 square yard = 9 square feet), and so does a time squared. "
        "Round only at the end.",
    },
    "rate_problems": {
        "easy": "Rate × time = total, total ÷ time = rate, and total ÷ rate = time. Decide which of the three the "
        "question asks for.",
        "medium": "Make the units match before multiplying or dividing: change hours to minutes (× 60) or minutes to "
        "hours (÷ 60) so they agree with the rate, and keep track of the decimal point.",
        "hard": "Build the rate from the totals first (total ÷ time), then use it. When two parts have different "
        "times, add the totals and the times; don't average the two rates.",
    },
    "letter_rates": "Treat each letter like a number. Write the rate for one unit (one minute, one hour, one item), "
    "then multiply by how many units the question asks about, changing units the same way you would with numbers.",
    "multi_step_rate": {
        "easy": "Do one step at a time: first the total (a count times a size, or an amount times a price), then the "
        "unit change or the percent.",
        "medium": "Chain the rates so the units cancel: miles ÷ (miles per gallon) = gallons, and gallons × (dollars "
        "per gallon) = dollars. Change a supply into the container's unit before dividing.",
        "hard": "Plan the chain of units from what you have to what the question asks for (liters → milliliters → "
        "bottles → bottles per hour), then do one step at a time.",
    },
    "compare_multipliers": {
        "easy": "Find each group separately (a fraction of the total), then subtract to see how many more.",
        "medium": "Change the run time into the same unit as the repeat times, divide to count each machine's parts, "
        "then subtract.",
        "hard": "Compare through a shared amount: find the time (or total) in one situation, then see how much the "
        "other does in that same time. With a letter, subtract the fractions over a common denominator.",
    },
    "density_area": {
        "easy": "Density = amount ÷ area, so amount = density × area and area = amount ÷ density.",
        "medium": "Use only the area that counts (subtract the part that can't be used), or find how much the density "
        "changed before multiplying by the area.",
        "hard": "Find the area first (from the sides, a ratio, or a formula), or split the region into parts with "
        "their own densities and add the parts' totals.",
    },
    "mass_density": {
        "easy": "Density is mass per unit of volume, so mass = density × volume.",
        "medium": "Find the cube's volume first (edge × edge × edge), then density = mass ÷ volume.",
        "hard": "Volume first: a cube is edge³, and a sphere is 4/3 πr³ with r half the diameter. To go from a mass "
        "back to an edge, find the volume (mass ÷ density), then take the cube root.",
    },
    "simplest_ratio": {
        "easy": "Write the two amounts in the order the question names them, then divide both by their greatest "
        "common factor.",
        "medium": "Find each rate first (total ÷ count), then write the two rates as a ratio and simplify.",
        "hard": "For part to whole, add the parts to get the whole. To join two ratios, rewrite them so the shared "
        "quantity has the same number in both.",
    },
    "equivalent_ratio": {
        "easy": "Equivalent ratios scale by the same number: find how many times bigger one known value is, then "
        "scale the other by the same amount.",
        "medium": "Cross multiply (or scale) to find the missing value; with a letter, keep it in the expression. If "
        "the unknown is inside an expression like x + 3, find that expression first, then x.",
        "hard": "Cross multiply, then collect the unknown on one side. With a total and a ratio, add the parts to "
        "find the size of one part.",
    },
    "ratio_equations": {
        "easy": "Divide both sides by the same thing to get the ratio the question asks for (from 3x = 12y, divide "
        "both sides by 3y to get x/y).",
        "medium": "Find x/y from the given equation, then rewrite the expression using x/y (for example, (x + y)/y = "
        "x/y + 1), or substitute for one letter.",
        "hard": "Solve each equation for one letter in terms of the next (a in terms of b, b in terms of c), then "
        "substitute.",
    },
    "scale_shapes": {
        "easy": "The scale factor is a new length ÷ the matching old length; multiply every length by it.",
        "medium": "Write the scale as a ratio (model to real, or length to width) and set up a proportion; a letter "
        "stays in the expression.",
        "hard": "Use the scale first (find the real length in the scale's unit), then change to the unit the question "
        "asks for.",
    },
    "keep_ratio": {
        "easy": "Keeping a ratio means multiplying both amounts by the same number.",
        "medium": "Find the ratio (or the rate) first. An increase in one amount gives an increase in the other equal "
        "to the ratio times that increase.",
        "hard": "Check each choice: a change keeps the ratio only if the new amounts simplify to the same ratio (or "
        "the rate stays the same).",
    },
    # --- Percentages (meza_psda.py)
    "percent_part_whole": {
        "easy": "Part = percent × whole, with the percent as a decimal (35% = 0.35). To find what percent a part is, "
        "divide the part by the whole and multiply by 100.",
        "medium": "Work backward with whole = part ÷ percent (as a decimal). In a two-way table, divide by the total "
        "of the row the question names, not the grand total.",
        "hard": "Change a small percent to a decimal carefully (0.35% = 0.0035). When the groups are percents and "
        "only one group is a count, find that group's percent, then the whole.",
    },
    "percent_change": {
        "easy": "New amount = start × (1 + percent) for an increase, or start × (1 − percent) for a decrease. Percent "
        "change = change ÷ starting value × 100.",
        "medium": "Percent change = (new − old) ÷ old × 100. If y = 1.35x, then y is 35% greater than x: subtract 1 "
        "from the multiplier.",
        "hard": "Read the two values carefully, then divide the change by the starting value. A change can be more "
        "than 100%: tripling is a 200% increase.",
    },
    "percent_multiplier": {
        "easy": "Increasing by p% multiplies by (1 + p/100); decreasing multiplies by (1 − p/100). So a 20% increase "
        "gives 1.2x.",
        "medium": "Write the percent as a decimal and add it to 1 (increase) or take it from 1 (decrease). To read "
        "the percent from a multiplier, find its distance from 1 and multiply by 100.",
        "hard": "Multiply the starting coefficient by the multiplier (1.5x grown by 20% is 1.5 × 1.2 = 1.8x). A fixed "
        "percent of the original for each item adds up: P = rate × number of items.",
    },
    "percent_original": {
        "easy": "The new amount is the original times the multiplier, so divide the new amount by the multiplier (by "
        "1.1 after a 10% increase).",
        "medium": "Divide the new amount by the multiplier: by 1.08 after an 8% increase, by 0.85 after a 15% "
        "decrease.",
        "hard": "Divide by the multiplier to get the original. If the question asks how many were removed, take the "
        "percent of the original (or subtract what is left).",
    },
    "two_changes": {
        "easy": "Do the changes one at a time: the second percent applies to the new amount, not the original.",
        "medium": "The same percent twice means multiplying by the same multiplier twice (0.85 × 0.85), not one 30% "
        "drop.",
        "hard": "Multiply the multipliers (1.4 × 0.75 = 1.05, a 5% increase). To work backward, divide by the product "
        "of the multipliers.",
    },
    "percent_of_percent": {
        "easy": "Take the second percent of the first group, not of everyone: 30% of half is 15% of the whole.",
        "medium": "A percent of a percent multiplies: 25% of 40% is 0.25 × 40% = 10%.",
        "hard": "Multiply down the layers, then subtract from 100% if the question asks who is left out. When parts "
        "have different percents, find each part's share of the whole and add them.",
    },
    "chained_percent": {
        "easy": "'p% of' means multiply by p/100; 'p% greater than' means multiply by 1 + p/100; 'p% less than' means "
        "multiply by 1 − p/100.",
        "medium": "Turn each statement into an equation, then substitute one into the other.",
        "hard": "Write each statement as a multiplier, start from the letter you know, and multiply along the chain.",
    },
    "scale_percent": {
        "easy": "When the drawing gets k times bigger, each unit on the drawing stands for 1/k as much real distance.",
        "medium": "Enlarging by p% multiplies drawing lengths by 1 + p/100, so divide the real distance per unit by "
        "that number.",
        "hard": "Find the new length of one old unit (× 1 + p/100 for an enlargement, × 1 − p/100 for a reduction), "
        "then divide the real distance by it.",
    },
    # --- One-variable data (meza_psda.py)
    "read_charts": {
        "easy": "Find the bar, row, or column of dots the question names and read its count from the scale; for 'how "
        "many more,' subtract two counts.",
        "medium": "In a frequency table, the data values are in one column and how often they occur is in the other. "
        "A value with frequency 0 is not in the data. For 'at least,' include the row at the cutoff.",
        "hard": "Each row stands for many data values: multiply each value by its frequency to find the total, or add "
        "the frequencies of every row that fits the condition.",
    },
    "center_measures": {
        "easy": "The median is the middle value of an ordered list; the mean is the total divided by the number of "
        "values.",
        "medium": "Put the values in order first. With an even count, the median is the mean of the two middle "
        "values. In a frequency table, count through the frequencies to find the middle data value, and divide the "
        "total by the sum of the frequencies, not by the number of rows.",
        "hard": "For each group, find where its median falls: the middle position for an odd count, or the mean of "
        "the two middle values for an even count. Then compare.",
    },
    "box_grouped": {
        "easy": "In a box plot, the line inside the box is the median; the box edges are the first and third "
        "quartiles, and the whisker ends are the minimum and maximum.",
        "medium": "Find the position of the median (the middle value), then use running totals to see which row of "
        "the table holds that position.",
        "hard": "Range = maximum − minimum, read whisker end to whisker end. A box plot shows the median, quartiles, "
        "and extremes, but never the mean. From intervals, the smallest possible mean uses the lowest value each "
        "interval allows.",
    },
    "data_change": {
        "easy": "Adding a value above the mean raises the mean; adding a value below the mean lowers it.",
        "medium": "Adding the same number to every value shifts the center by that number but leaves the spread the "
        "same. A change far from the middle moves the mean but often not the median. Removing the value farthest from "
        "the mean changes the mean the most.",
        "hard": "Check each measure separately. The median depends only on the middle values, so it stays put when "
        "those don't change; the mean depends on every value.",
    },
    "compare_sets": {
        "easy": "Compute each mean (total ÷ count) and compare them.",
        "medium": "Judge standard deviation by eye: a shifted copy has the same spread, and values bunched near the "
        "center have a smaller standard deviation. A few large values pull the mean above the median.",
        "hard": "Symmetric data have the mean equal to the median. Scaling every frequency by the same k does not "
        "change the mean or the median. A summary table shows only what it lists.",
    },
    "mean_totals": {
        "easy": "Mean × count = total. Find the total the mean requires, then subtract the values you know.",
        "medium": "Write the condition as an equation using totals: mean = total ÷ count.",
        "hard": "Work with totals, not means: total = mean × count. Subtract totals to find a removed value, and add "
        "totals (then divide by the combined count) to combine groups.",
    },
    # --- Two-variable data (meza_psda.py)
    "read_xy": {
        "easy": "Each point's height is its value: find the x-value on the horizontal axis, go straight up to the "
        "graph, and read straight across to the vertical axis. The greatest value is the highest point.",
        "medium": "Average rate of change = (change in y) ÷ (change in x) between two points; it is negative when the "
        "value falls. When only every other gridline is numbered, count gridlines to read the values in between. "
        "'Increased the most' is about the steepest rise, and a mean of several readings is their total ÷ how many.",
        "medium:avg": "Read each year's value (count gridlines up from a numbered one when needed), add the values, "
        "and divide by how many years there are, counting both the first and the last year.",
        "medium:change": "The greatest increase between two consecutive years is the steepest rising segment, not the "
        "highest point. Read each value, counting gridlines from a numbered one, and subtract.",
        "medium:match": "Match each part of the story to a piece of the graph: a constant rate is a straight segment, "
        "no change is a flat segment, a faster rate is a steeper segment, and going back down is a falling segment.",
        "hard": "When x counts days after a date, turn each date into an x-value first: subtract the starting day "
        "(June 15 is 15 − 3 = 12 days after June 3). Then read the graph at that x, not at the date itself.",
        "hard:running": "On a running-total graph, the steepness is the rate: flat means a rate of 0, and a higher "
        "total is not a faster rate.",
        "hard:running_rate": "The average rate over a stretch of a running-total graph is (change in total) ÷ "
        "(number of days). Days when the total stays flat still count as days.",
    },
    "fit_predict": {
        "easy": "A prediction comes from the line (or the trend), not from a data point: go up from the x-value to the "
        "line and read across.",
        "medium": "Actual value = the data point; predicted value = the line at the same x. A point above the line has "
        "an actual value greater than predicted.",
        "hard": "Find the data point the question describes first, then compare it with the model at the same x. The "
        "model predicts too much for points below it.",
        "hard:curve": "A prediction comes from the model, not from the data points: go up from the x-value to the "
        "curve and read across.",
        "hard:curve_gap": "Actual value = the data point; predicted value = the curve at the same x. Read both, "
        "counting gridlines from a numbered one, then subtract.",
        "hard:described": "Apply the conditions in order: first keep only the points on the named side, then find the "
        "highest of those. Use the equation to compute the predicted value at its x.",
        "hard:greater": "Count only the points on the named side. The model predicts too much for points below the "
        "line.",
    },
    "fit_slope": {
        "medium:meaning": "The slope is the predicted change in y for each increase of 1 in x, in y's units: when y is "
        "in thousands of dollars, a slope of 1.5 means $1,500.",
        "hard:several": "Put the change in x into x's units first (30 minutes = 0.5 hour; 500 feet = 0.5 thousand "
        "feet), multiply by the slope, then give the answer in the units the question asks for.",
        "easy": "Points that rise from left to right show a positive association (positive slope); points that fall "
        "show a negative one.",
        "medium": "Slope = rise ÷ run using the numbers on the axes, not the count of grid squares. It is the "
        "predicted change in y for each increase of 1 in x.",
        "hard": "The slope is the change for 1 unit of x: multiply it by the number of units for a bigger change, and "
        "read the scale when each gridline stands for several units.",
    },
    "best_model": {
        "easy": "Check signs first: the direction of the data gives the sign of the slope, and where the data meet the "
        "y-axis gives the sign of the y-intercept.",
        "easy:exp_growth": "In y = a(b)^x, a is the value at x = 0 and b is the factor for each step of 1: greater "
        "than 1 for growth.",
        "easy:graph_fit": "A line of best fit follows the direction of the data and has points on both sides of it "
        "along its whole length.",
        "medium": "Estimate the y-intercept where the data meet x = 0 and the slope from two far-apart spots, then "
        "check each choice at both ends of the data: the right line passes through the middle of the points at both "
        "ends.",
        "hard": "The y-intercept is the value at x = 0, even when the axis starts somewhere else: extend the line "
        "back to x = 0.",
        "hard:quad": "A parabola that opens down has a negative x² coefficient, and one that opens up has a positive "
        "one. The constant term is where the parabola crosses the y-axis.",
        "hard:decay": "In y = a(b)^x, a is the value at x = 0 and b is the factor for each step of 1: between 0 and 1 "
        "for decay.",
    },
    "lin_vs_exp": {
        "medium:table": "Linear means y changes by the same amount for each increase of 1 in x. Check the x-steps as "
        "well as the y-steps: equal y-changes over unequal x-steps are not linear.",
        "easy": "Linear: the same amount added or subtracted each step (a straight line). Exponential: multiplied by "
        "the same factor each step (a curve).",
        "medium": "A percent of the current amount each period is exponential; a percent of a fixed amount is just a "
        "fixed amount, so it is linear. In a table, check whether y changes by the same amount for each 1 in x.",
        "hard": "A constant percent of x is a constant times x: linear. Exponential growth adds more each period, so "
        "it eventually passes any linear growth.",
    },
    "model_change": {
        "easy": "A point on the line doesn't move it. A point above or below the line at the middle x-value shifts the "
        "line up or down without tilting it.",
        "medium": "Multiplying every y-value by k multiplies both the slope and the y-intercept by k. Adding c to "
        "every y-value then raises the y-intercept by c and leaves the slope alone.",
        "hard": "A point far from the line pulls the line toward it (removing one lets the line move away). Compare "
        "its x-value with the mean of the x-values: a pull right of the middle tilts the slope one way, a pull left of "
        "the middle tilts it the other way.",
    },
    "doubling": {
        "easy": "Each doubling multiplies by 2, so k doublings multiply by 2^k. To go back to the start, divide by "
        "2^k.",
        "medium": "Count the doublings first (time ÷ time per doubling), then multiply or divide by 2 to that power.",
        "medium:time": "Find the growth factor (final ÷ start) and write it as a power of 2 to count the doublings; "
        "then multiply by the time per doubling.",
        "hard": "Put the whole time span into one unit first (minutes, or days), divide by the time per doubling, then "
        "divide by 2 to that power.",
    },
    "prob_counts": {
        "easy": "Probability = (number of ways that fit) ÷ (total number). The bottom is everything that could be "
        "picked; 'not' means the total minus the ones that fit.",
        "easy:rate": "'k out of every m' is the probability k ÷ m. 'Not' is 1 minus that probability.",
        "medium": "Find the total first by adding every group (or by working out the groups that are described as "
        "fractions); then the probability is the part that fits over that total.",
        "medium:expr": "The total is the sum of every group's expression. The probability is the group's expression "
        "over that total.",
        "hard": "Count only the numbers that pass both tests. The bottom is every number that could be picked, not "
        "just the ones in the second condition's range.",
        "hard:expr3": "Add all three groups for the total; 'not' a color means the other two groups on top.",
    },
    "table_prob": {
        "easy": "When one person or thing is picked from the whole table, the bottom of the fraction is the grand "
        "total. A row or column total goes on top.",
        "easy:missing": "Every cell adds up to the grand total, so the missing cell is the grand total minus all the "
        "other cells.",
        "medium": "'A and B' is one cell. Over the whole group, it goes over the grand total (add every cell when no "
        "totals are shown).",
        "hard": "Fill in what is missing from the totals that are given, then put the part that fits over the grand "
        "total.",
        "hard:either": "'A or B' is the row plus the column minus the cell they share, so the overlap is counted "
        "once. The bottom is the grand total.",
    },
    "cond_prob": {
        "all": "'Given that,' 'of the,' and 'if one of the ___ is selected' name the group you choose from. That "
        "group's total is the bottom of the fraction; the part of it that fits is the top.",
        "medium:closest": "Find the fraction of the column total first, then compare each group's count with it.",
        "hard:props": "Proportions work like counts: divide the cell by the given group's total, not by 1.",
        "hard:story": "Work out how many are in the given group from the story first. That number is the bottom.",
    },
    "prob_backward": {
        "easy": "Number = probability × total.",
        "medium": "Turn each probability into a count (probability × total), then subtract them from the total.",
        "hard": "A 'given that' probability is a fraction of that row or column. Use it to find the group's total, "
        "then the missing cell.",
        "hard:round": "The expected number is probability × total. Round only at the end.",
    },
    "sample_estimate": {
        "easy": "A random sample stands in for the whole group: the fraction of the sample with the trait, times the "
        "size of the whole group, is the best estimate.",
        "easy:mean": "Find the mean of the sample first; the mean per unit times the number of units is the best "
        "estimate of the total.",
        "medium": "Add the sample counts that fit the question first, then scale that fraction up to the whole group.",
        "medium:statement": "A sample can only estimate the whole group. A conclusion should call the number a best "
        "estimate, never an exact count.",
        "medium:range": "Work out the best estimate (it does not need to be a whole number), then find the range it "
        "falls in.",
        "hard": "A count of people or things is a whole number, so turn a rounded percent back into a count first. "
        "Then scale the representative group up: the number of groups times the average group size.",
        "hard:win": "Estimate each side's votes for the whole group, then subtract: the difference in the sample "
        "fraction times the number of voters.",
    },
    "moe_conclusion": {
        "all": "Estimate ± margin of error gives the plausible values for the mean or percent of the whole "
        "population that was sampled. Inside the range is plausible; outside is unlikely but not impossible.",
        "medium": "The plausible range is about one number: the mean or percent of the population that was sampled. "
        "It says nothing about individual values, the sample itself, or a larger group.",
        "hard:recording": "A margin of error measures only the variation that comes from random sampling. It does "
        "not cover mistakes in how the data were collected or recorded.",
    },
    "plausible_range": {
        "all": "The plausible values run from estimate − margin of error to estimate + margin of error.",
        "medium:find_moe": "The margin of error is the distance from the estimate to either end of the range: half "
        "the range's width.",
        "hard": "Find the plausible percents first (estimate ± margin), then turn each end into a count by taking "
        "that percent of the whole population.",
    },
    "sample_size_moe": {
        "all": "With margins of error calculated the same way, a larger random sample gives a smaller margin of "
        "error. Sample size does not push the estimate up or down.",
        "hard:double": "A larger sample makes the margin of error smaller, but doubling the sample does not halve it.",
    },
    "apply_group": {
        "all": "Results from a random sample apply to the whole group the sample was chosen from: every limit on who "
        "could be chosen (place, grade, age, subject) stays. They do not apply to a group with people who could not "
        "have been chosen.",
        "hard:table": "A table can show part of the sample; the results still apply to the whole group the full "
        "sample was chosen from.",
        "hard:cause": "Random sampling lets results apply to the population sampled. Only random assignment of the "
        "treatments lets you conclude cause and effect; without it, only a relationship.",
    },
    "sample_guarantee": {
        "all": "A random sample guarantees facts about the sample itself and that its result is the best estimate "
        "for the population. It guarantees nothing exact about the population, another sample, or another place.",
    },
    "biased_sample": {
        "all": "A sample represents a population only if everyone in it could be chosen at random. If the way people "
        "were chosen is tied to what is being measured, the results are biased, however many are asked.",
        "hard": "People who choose to respond (call-in, online, or text polls) often feel more strongly than others, "
        "so a volunteer sample is biased. Neither a bigger poll nor a poll biased the other way fixes it.",
    },
    # --- Geometry and Trigonometry (meza_geometry.py): Area and volume
    "rect_measures": {
        "all": "For a rectangle, area = length × width and perimeter = 2(length + width). Write the formula, fill in "
        "the two measures you know, and solve for the one you don't.",
        "medium": "Half the perimeter is length + width. Find the missing side from that, then use it for whatever "
        "the question asks.",
        "hard": "Two facts, two unknowns: length + width (half the perimeter) and length × width (the area). Look for "
        "the two numbers that fit both.",
        "hard:rel_A_P": "Write the length in terms of the width, use the area to find the width, then build the "
        "perimeter.",
    },
    "triangle_area": {
        "all": "Area of a triangle = ½ × base × height. The height meets the base at a right angle.",
        "medium:right_legs": "In a right triangle the two legs are a base and a height. The hypotenuse is never the "
        "height.",
        "hard": "Write the base in terms of the height, put both into ½ × base × height, and solve.",
    },
    "triangle_perimeter": {
        "all": "The perimeter is the sum of all three sides, so the missing side is the perimeter minus the sides you "
        "know.",
        "medium": "An isosceles triangle has two equal sides. Take the third side away from the perimeter, then split "
        "what's left between the two equal sides.",
        "hard": "Add the three expressions, set the sum equal to the perimeter, solve for x, then find the side the "
        "question asks for.",
    },
    "two_rectangles": {
        "all": "The side the rectangles share is the link: find it from the rectangle you know everything about "
        "(area ÷ side), then use it with the other rectangle's area.",
    },
    "scale_factor": {
        "all": "If every length is multiplied by k, perimeters are multiplied by k, areas (and surface areas) by k², "
        "and volumes by k³.",
        "hard:reverse": "The area factor is the side factor squared, so the side factor is the square root of the area "
        "factor.",
    },
    "similar_perimeter": {
        "all": "In similar triangles, every pair of matching sides has the same ratio, and so do the perimeters. "
        "Perimeter ratio = side ratio.",
        "hard": "Add the three sides you are given to get that triangle's perimeter first, then use the ratio of the "
        "perimeters.",
    },
    "area_perimeter_expression": {
        "all": "Write the formula (area = length × width, perimeter = 2(length + width)) with the expressions in it, "
        "then multiply out carefully.",
        "medium:square_area": "(s + c)² means (s + c)(s + c): there are two middle terms, so the answer has 2c·s in "
        "the middle.",
        "hard:triangle_area": "Don't forget the ½ in the triangle area formula; take it before you distribute.",
    },
    "circle_measures": {
        "all": "Circumference = 2πr = πd, and area = πr². Find the radius first; everything else comes from it.",
    },
    "circle_three_points": {
        "all": "The circumference is π × the diameter. Find the length of the diameter from its two endpoints.",
        "medium": "Use the distance formula, √((x₂ − x₁)² + (y₂ − y₁)²), for a diameter on a slant.",
        "hard": "An angle inscribed in a circle is a right angle exactly when it stands on a diameter, so the two "
        "points at the ends of the right angle's sides are the ends of a diameter.",
    },
    "cylinder_measures": {
        "all": "Volume of a cylinder = πr²h (on the reference sheet). Use the radius, not the diameter.",
        "hard": "Put what you know into V = πr²h and solve for the missing measure; divide out the π first.",
        "medium:Vh_r": "Put the volume and height into V = πr²h, divide by πh to get r², then take the square root.",
    },
    "cone_volume": {
        "all": "Volume of a cone = ⅓πr²h (on the reference sheet): one third of a cylinder with the same base and "
        "height. Use the radius, not the diameter.",
        "hard": "Put the volume and height into V = ⅓πr²h, multiply by 3, divide by πh, take the square root to get "
        "r, then double it for the diameter.",
    },
    "sphere_volume": {
        "all": "Volume of a sphere = (4/3)πr³ (on the reference sheet). Use the radius, not the diameter.",
        "hard": "Undo the formula in reverse order: divide by π, multiply by 3/4, then take the cube root.",
    },
    "percent_radius_volume": {
        "all": "Find the new radius first (p% more: multiply by 1 + p/100; p% less: by 1 − p/100), then put it into "
        "the volume formula. The volume does not change by p%, because the radius is squared.",
    },
    "prism_measures": {
        "all": "For a right rectangular prism, volume = length × width × height, and surface area = 2(lw + lh + wh): "
        "three pairs of matching faces.",
        "medium:SA_scale": "If every dimension is multiplied by k, every face's area is multiplied by k², so the "
        "surface area is too.",
        "hard": "Use the surface area to find the missing dimension: halve it, take away lw, divide by l + w. Then "
        "find the volume.",
    },
    "cube_measures": {
        "all": "A cube with edge s has volume s³ and surface area 6s² (six square faces).",
        "medium": "Find the edge first (the cube root of the volume), then use it for the surface area.",
        "hard": "Find the edge first: surface area ÷ 6 is one face, and its square root is the edge.",
    },
    "dimension_expression": {
        "all": "Name the one measure the question gives a letter to, write the other measure in terms of it, then "
        "put both into the formula.",
    },
    "removed_area": {
        "all": "Area left = whole area − area removed. Find each area first, then subtract.",
        "hard": "Four corners means four squares to take away.",
    },
    "similar_area": {
        "all": "When every side is multiplied by k, the area is multiplied by k² (for any shape).",
        "medium": "Going from the bigger shape to the smaller one, divide the area by k².",
        "hard": "The scale factor is the ratio of the matching sides; square it for the areas.",
    },
    "rect_percent_area": {
        "all": "A p% increase multiplies a length by 1 + p/100 and a p% decrease by 1 − p/100. The area is multiplied "
        "by both factors.",
    },
    # --- Geometry and Trigonometry (meza_geometry.py): Lines, angles, and triangles
    "similarity_condition": {
        "all": "Triangles are similar by angle-angle (two pairs of matching angles equal) or side-angle-side (one pair "
        "of matching angles equal and the two pairs of sides that form them in the same ratio). Matching parts sit in "
        "the same position in the names: A with D, B with E, C with F.",
    },
    "intersecting_lines": {
        "all": "Vertical angles (across from each other) are equal; angles next to each other along a line add to "
        "180°.",
        "medium": "Set the two vertical angles equal and solve for x; then use 180° for an angle next to them.",
        "hard": "Use a vertical angle to move a known angle next to the others along one line, then subtract from "
        "180°.",
    },
    "parallel_angles": {
        "all": "When a line crosses two parallel lines, the four angles at one crossing copy the four at the other. "
        "Angles in matching places, alternate interior angles, and alternate exterior angles are equal; same-side "
        "interior angles add to 180°.",
        "hard": "Turn each given angle into an angle of the triangle (a straight line, or alternate interior angles), "
        "then use the 180° in a triangle.",
    },
    "triangle_angles": {
        "all": "The three angles of a triangle add to 180°.",
        "medium": "The other two angles share whatever is left of 180°, so each one is less than that.",
        "hard": "Add the three expressions, set the sum to 180, solve for x, then find the angle asked for.",
    },
    "similar_parts": {
        "all": "Similar triangles have equal matching angles and matching sides in one ratio (the scale factor). Use "
        "the order of the letters to match the parts.",
        "hard": "Multiplying every coordinate by the same positive k is a dilation: the triangles are similar, so the "
        "angles don't change.",
    },
    "congruent_angle": {
        "all": "Congruent triangles have equal matching angles. Match the letters by their order in the statement, "
        "then use the 180° in a triangle to find the angle no one gave you.",
    },
    "right_triangle_points": {
        "all": "The two acute angles of a right triangle add to 90°; angles along a straight line add to 180°; and "
        "each small triangle's angles add to 180°.",
    },
    "parallel_triangles": {
        "all": "A segment parallel to one side of a triangle cuts off a smaller triangle similar to the whole one, so "
        "matching sides are in one ratio.",
        "medium": "Two segments that cross between parallel lines make two similar triangles (vertical angles and "
        "alternate interior angles).",
        "hard": "Find the missing side with the ratio of the similar triangles, then use ½ × base × height.",
    },
    "must_be_true": {
        "all": "Check each statement on its own. Equal corresponding, alternate interior, or alternate exterior angles "
        "prove two lines parallel; so do same-side angles that add to 180°. Vertical angles and angles along one line "
        "prove nothing: they are equal (or add to 180°) whatever the lines do.",
        "hard": "Two sides in the same ratio around a shared angle make the triangles similar: matching sides scale by "
        "the ratio, matching angles are equal, the cut is parallel, and areas scale by the ratio squared.",
    },
    "inner_triangle_angle": {
        "all": "Angles along a straight line add to 180°, and the angles of each triangle add to 180°. An outside angle "
        "of a triangle equals the sum of the two inside angles across from it.",
    },
    "pentagon_angles": {
        "all": "The angles of a pentagon add to (5 − 2) × 180 = 540°.",
        "medium": "A side that crosses two parallel sides makes same-side interior angles, which add to 180°.",
        "hard": "The two angles between the parallel sides add to 180°, so the other three add to 540 − 180 = 360°.",
    },
    "square_triangles": {
        "all": "Every corner of a square is 90°, so the two acute angles of each corner triangle add to 90°; the "
        "angles along a side add to 180°.",
    },
    "dilation_angle": {
        "all": "A dilation multiplies every side length by the scale factor but leaves every angle the same.",
    },
    "inner_pythagorean_area": {
        "all": "Use the Pythagorean theorem in the small right triangle to find the missing leg, then use it as a "
        "height in ½ × base × height.",
        "hard": "A triangle's height can fall outside it: for triangle ABD, the height from A is AC.",
    },
    "proof_statement": {
        "all": "A statement proves something only if it could be false otherwise. Statements that are always true "
        "(vertical angles, angles along a line, facts already given) prove nothing.",
        "easy": "A triangle is equilateral when all its angles are 60° (equal angles face equal sides).",
    },
    # --- Geometry and Trigonometry (meza_geometry.py): Right triangles and trigonometry
    "sine_side": {
        "all": "SOH CAH TOA: sin = opposite ÷ hypotenuse. Multiply the hypotenuse by the sine to get the opposite side.",
        "medium": "Use the sine to find the opposite side, then the Pythagorean theorem for the third side.",
        "hard": "Divide the opposite side by the sine to get the hypotenuse, then use the Pythagorean theorem.",
    },
    "trig_ratio": {
        "all": "SOH CAH TOA: sin = opposite ÷ hypotenuse, cos = adjacent ÷ hypotenuse, tan = opposite ÷ adjacent, all "
        "measured from the angle the question names.",
        "medium": "Find the hypotenuse with the Pythagorean theorem before you use sine.",
        "hard": "Switch angles and the sides switch roles: the side opposite B is next to A.",
    },
    "pythagorean_side": {
        "all": "In a right triangle, leg² + leg² = hypotenuse² (a² + b² = c², on the reference sheet). The hypotenuse "
        "is the side across from the right angle.",
    },
    "isosceles_right": {
        "all": "An isosceles right triangle is a 45°-45°-90° triangle (reference sheet): the hypotenuse is a leg × √2, "
        "so a leg is the hypotenuse ÷ √2.",
        "medium": "If the hypotenuse is h, each leg is (h√2)/2, so the perimeter is h + h√2. Match it to the perimeter "
        "given.",
        "medium:hyp_leg": "An isosceles right triangle is a 45°-45°-90° triangle (reference sheet): the hypotenuse is a "
        "leg × √2, so a leg is the hypotenuse ÷ √2, which is (h√2)/2.",
        "hard": "Find the hypotenuse from the perimeter (h + h√2), then a leg is (h√2)/2.",
        "hard:hyp_perimeter": "Each leg is the hypotenuse ÷ √2, which is (h√2)/2. Add the two legs and the hypotenuse for "
        "the perimeter.",
    },
    "special_angle_trig": {
        "all": "30°-60°-90° and 45°-45°-90° triangles are on the reference sheet: sin 30° = 1/2, sin 45° = √2/2, "
        "sin 60° = √3/2, and tan 30° = √3/3, tan 45° = 1, tan 60° = √3.",
        "medium": "The two acute angles add to 90°; find the other angle first, then its ratio. The side lengths don't "
        "change a ratio.",
        "hard": "In a 30°-60°-90° triangle the short leg (across from 30°) is half the hypotenuse, and the long leg is "
        "the short leg × √3.",
    },
    "cosine_side": {
        "all": "SOH CAH TOA: cos = adjacent ÷ hypotenuse, so the hypotenuse times the cosine is the side next to the "
        "angle.",
        "medium": "Divide the side next to the angle by the cosine to get the hypotenuse.",
        "hard": "The side you're given is across from the angle, so it isn't in the cosine. Use the fraction's own "
        "right triangle (its third side) to get the sine, then the hypotenuse, then the side you need.",
    },
    "nested_right_trig": {
        "all": "The small triangle shares an angle with the big one (and DE ∥ BC), so the two are similar: an angle "
        "has the same sine, cosine, and tangent in both. Use the big triangle's sides.",
    },
    "equilateral_height": {
        "all": "The height of an equilateral triangle splits it into two 30°-60°-90° triangles: half a side is the "
        "short leg and the height is the long leg, so height = half a side × √3.",
    },
    "hypotenuse_expression": {
        "all": "Write each leg in terms of x, then hypotenuse = √(leg² + leg²). (x − c)² has a middle term: "
        "x² − 2cx + c².",
    },    "radical_legs_hyp": {
        "all": "Square each leg: (a√k)² = a² × k. Add, then take the square root. When the coefficients are a "
        "Pythagorean triple, the hypotenuse is that triple's third number times √k.",
        "hard": "Square each leg, add, then simplify the square root by pulling out the largest perfect square.",
    },
    "inscribed_rectangle": {
        "all": "The diagonal of a rectangle inscribed in a circle is a diameter. A diagonal twice the short side makes "
        "a 30°-60°-90° triangle (reference sheet): sides s and s√3, diagonal 2s, area s²√3.",
    },    "pythagorean_square": {
        "all": "a² + b² = c². When the question asks for a square, stop before taking the square root.",
        "hard": "Square the whole side, root included: (p√k)² = p² × k.",
    },
    "similar_tangent": {
        "all": "Similar triangles have equal matching angles, so a matching angle has the same tangent. Find the "
        "angle's partner in the triangle whose sides you know, then tan = opposite ÷ adjacent.",
        "hard": "Match the letters in the order given (A with S, B with T, C with R), find the missing side with the "
        "Pythagorean theorem, then use the tangent.",
    },
    "hypotenuse_form": {
        "all": "Hypotenuse = √(leg² + leg²). To write √n as a√k, pull out the largest perfect square: √80 = √(16 × 5) "
        "= 4√5.",
        "easy": "Hypotenuse = √(leg² + leg²); in the form √k, k is the sum of the squares of the legs.",
    },
    "same_center_circle": {
        "all": "In (x − h)² + (y − k)² = r², the right side is r², not r. Take the square root to get the radius, change "
        "the radius, then square it again. The same center means the left side doesn't change.",
        "hard:root": "The radius doesn't have to be whole: if r² = 7, then r = √7. Multiplying the radius by n multiplies "
        "r² by n².",
    },
    "radius_diameter": {
        "all": "Diameter = 2 × radius, and radius = diameter ÷ 2.",
        "medium": "Diameter = 2 × radius. Change the units and halve (or double) in two separate steps.",
        "hard": "Diameter = 2 × radius, so set the diameter's expression equal to 2 times the whole radius expression.",
    },
    "arc_circumference": {
        "all": "An arc is the same fraction of the circumference as its degrees are of 360°: arc length ÷ circumference = "
        "degrees ÷ 360.",
        "hard:major": "Match the length with the right degrees: the major arc measures 360° minus the minor arc.",
    },
    "circle_equation": {
        "all": "A circle with center (h, k) and radius r has the equation (x − h)² + (y − k)² = r². The signs inside the "
        "parentheses are the opposite of the center's, and the right side is squared.",
        "hard": "The radius is the distance from the center to any point on the circle, so r² = (change in x)² + (change "
        "in y)².",
    },
    "tangent_axis": {
        "all": "Compare the radius with the distance from the center to the axis. Equal: 1 point. Radius longer: 2 points. "
        "Radius shorter: 0 points. The distance to the y-axis is the size of h; the distance to the x-axis is the size of k.",
    },
    "diameter_endpoint": {
        "all": "The center is the midpoint of every diameter, so the move from P to the center, made twice, lands on Q.",
        "hard": "Complete the square to find the center. It is the midpoint of the diameter, so make the move from P to the "
        "center twice.",
    },
    "general_form_constant": {
        "all": "Write the standard form first, (x − h)² + (y − k)² = r². Multiplied out with everything on the left, "
        "a = −2h, b = −2k, and c = h² + k² − r².",
    },
    "center_right_angle": {
        "all": "Use the Pythagorean theorem twice. First the numbers added to h and k are the legs of a right triangle whose "
        "hypotenuse is the radius. Then two radii are the legs of a right triangle whose hypotenuse is AB.",
    },
    "radius_from_equation": {
        "all": "In (x − h)² + (y − k)² = r², the right side is r², so the radius is its square root.",
        "hard": "Group the x-terms and the y-terms, take half of each middle number, square it, and add it to both sides. "
        "Then the right side is r².",
    },
    "shift_circle": {
        "all": "Move the center, then rewrite the equation. Because the equation has (x − h) and (y − k), the signs look "
        "backward: up and right put a minus inside, and down and left put a plus. The right side doesn't change.",
    },
    "shift_resize_circle": {
        "all": "Do the two changes separately. Move the center (the signs inside look backward), then change the radius and "
        "square it for the right side.",
    },
    "angle_radians": {
        "all": "180° = π radians, so multiply degrees by π/180 and simplify.",
        "medium": "Find the angle in degrees first, then multiply by π/180.",
        "hard": "Put both angles in degrees, subtract from 180°, then multiply by π/180.",
    },
    "two_diameters_arc": {
        "all": "Two diameters cut a circle into four arcs, and opposite arcs are equal. So one small arc plus one big arc is "
        "half the circumference.",
    },
    "angle_difference": {
        "all": "A difference converts just like an angle. Radians to degrees: multiply by 180/π.",
        "medium": "A difference converts just like an angle. Degrees to radians: multiply by π/180.",
        "hard": "Convert the difference to degrees first, so both numbers have the same unit. Then add or subtract.",
    },
    "arc_fraction": {
        "all": "Fraction of the circle = arc length ÷ circumference, and circumference = 2πr. The π cancels.",
        "hard": "Get the radius from the area (πr²) first. Then the fraction is arc length ÷ 2πr.",
    },
    "interior_point": {
        "all": "Plug the point into the left side of the equation. Less than r² means inside, equal to r² means on the circle, "
        "and more than r² means outside. A point on the circle is not in the interior.",
    },
    "trig_of_radians": {
        "all": "Change radians to degrees (multiply by 180/π), then use the special triangles on the reference sheet.",
        "medium": "Find the reference angle, use the special triangle, then choose the sign from the quadrant: x is cosine and "
        "y is sine on the unit circle.",
        "hard": "Add or subtract full turns (360°, or 2π) until the angle is between 0° and 360°. Its sine, cosine, and tangent "
        "don't change.",
    },
    "angle_multiple_trig": {
        "all": "Multiply first to get the new angle, simplify the fraction, and only then take the sine, cosine, or tangent.",
    },
    "radian_letter": {
        "all": "Multiply the degrees by π/180 and simplify until the top matches the form in the question. The bottom is the "
        "letter.",
        "hard": "Find the angle the question asks about in degrees first, then multiply by π/180 and simplify.",
    },
    "circle_letter_constant": {
        "all": "In x² + y² + ax + by + (last term) = 0, the last term equals h² + k² − r². Find the center and r², then solve "
        "for the letter.",
        "hard": "Same center means the same h and k. Get circle B's r² from the point, then divide by the square of how many "
        "times as long its diameter is to get circle A's r².",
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
    "infinite_two_constants": "Write the simplified left side right above the right side and match them term by term.",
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
    "scaled_input": "Check with a number: let the constant be 1, work out each side, and compare with the choices.",
    "exp_word_model": "Check the first step: after one period the amount should be the start times the base.",
    "graph_intercept_meaning": "Say the point out loud with units: 'at x hours, there are y bacteria.'",
    "graph_point_meaning": "Find the point on the graph: top = maximum, left edge (x = 0) = start, on the x-axis = ground.",
    "table_combo": "Desmos: type the table, use a regression y₁ ~ mx₁ + b, then define the new function and find its "
    "value at 0.",
    "quad_letter_intercept": "Graph it in Desmos (use any value for a missing constant that fits the given point).",
    "translate_function": "Check in Desmos: graph f and your answer; the answer should be the same curve, moved.",
    "func_extreme": "Graph it in Desmos and click the vertex.",
    "func_y_intercept": "Graph it in Desmos and click where it crosses the y-axis.",
    "revenue_max": "Golden rule: does it ask for the price or for the money? They are the two coordinates of the vertex.",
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
    "shift_through_point": "Check: put the point into your new function; both sides should match.",
    "quad_no_solution_letter": "Check your answer and the next integer over: one should give no solution, the other not.",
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
    "factor_out_letter": "Check: pick numbers for the other letters, solve, and test each choice.",
    "equiv_expression": "Desmos check: graph the original and a choice; equivalent expressions give the same graph.",
    "factor_letter": "Desmos: graph the quadratic; a factor x + k means a zero at x = −k.",
    "identity_constants": "Plug in easy values of x (0 and 1) on both sides to get quick equations for the letters.",
    "poly_subtract": "Rewrite the subtraction as adding the opposite of every term before combining.",
    "factor_patterns": "Check by multiplying your answer back out.",
    "solve_formula": "Check: pick numbers, find the letter from the formula, and test each choice.",
    "poly_division": "Desmos: graph p(x); it crosses the x-axis at x = k exactly when x − k is a factor.",
    # --- Problem-Solving and Data Analysis (meza_psda.py)
    "unit_convert": "Write each fact as a fraction equal to 1 (12 inches / 1 foot) and check that the units you don't "
    "want cancel. Sense check: a smaller unit means a bigger number.",
    "rate_problems": "Write the units with every number (pages per minute × minutes = pages). If the units don't come "
    "out to what the question asks for, the setup is wrong.",
    "letter_rates": "Pick easy numbers for the letters, work the answer out with arithmetic, and see which expression "
    "gives the same number.",
    "multi_step_rate": {
        "easy": "A fee taken away leaves (100 − fee)% of the amount; a tax added gives (100 + tax)%.",
        "medium": "Write the units with every number; the units you don't want should cancel (miles ÷ miles per "
        "gallon = gallons).",
        "hard": "Before calculating, write the chain of units from start to finish; each step should cancel one unit.",
    },
    "compare_multipliers": {
        "easy": "'How many more' is a subtraction of two totals; neither total alone is the answer.",
        "medium": "'How many more' is a subtraction of two totals; neither total alone is the answer.",
        "hard": "Find the shared amount first (the same number of hours for both pumps, or the same n), then compare.",
    },
    "density_area": "Check the units: (people per square mile) × (square miles) = people.",
    "mass_density": "A cube's volume uses the edge three times; squaring it gives the area of one face, not the "
    "volume.",
    "simplest_ratio": "Order matters: 'red to green' puts red first.",
    "equivalent_ratio": "Ratios multiply; they don't add. Keeping the same difference instead of the same ratio is "
    "the most common trap.",
    "ratio_equations": "Check which letter is on top: x/y and y/x are reciprocals, and both usually appear as choices.",
    "scale_shapes": "Match corresponding sides (the same part of each shape) before you divide.",
    "keep_ratio": "Adding the same number to both amounts changes a ratio; multiplying both by the same number keeps "
    "it.",
    # --- Percentages (meza_psda.py)
    "percent_part_whole": "Move the decimal point two places to change a percent to a decimal, then check the answer "
    "is a sensible size.",
    "percent_change": "Always divide by the starting value, not the new one.",
    "percent_multiplier": "Check with x = 100: increasing 100 by 9% gives 109, so the multiplier is 1.09.",
    "percent_original": "Taking 8% off the new amount does not undo an 8% increase, because the 8% was of the smaller "
    "original.",
    "two_changes": "Never add or subtract the two percents; multiply the multipliers.",
    "percent_of_percent": "Ask 'percent of what?' for every percent in the question.",
    "chained_percent": "Start from 100 and follow each statement in order to check your answer.",
    "scale_percent": "Sense check: a bigger drawing means each unit covers less real distance, and a smaller drawing "
    "means more.",
    # --- One-variable data (meza_psda.py)
    "read_charts": "Read the axis labels first so you know which numbers are values and which are counts.",
    "center_measures": "Always order the data before finding a median.",
    "box_grouped": "A box plot can't tell you the mean or the number of values.",
    "data_change": "'Must be true' means true for every possible case, not just one.",
    "compare_sets": "Calculate means and medians when the values are given, but judge standard deviation by looking: "
    "the SAT never asks you to calculate it.",
    "mean_totals": "Turn every mean into a total first; totals can be added and subtracted, means can't.",
    # --- Two-variable data (meza_psda.py)
    "read_xy": "Read the axis titles and units before reading any values.",
    "fit_predict": "'Predicted' means the line or curve; 'actual' means the data point.",
    "fit_slope": "Always read the scale on each axis; one gridline is not always one unit.",
    "best_model": "Rule out choices by sign first, then by size.",
    "lin_vs_exp": "Ask: is the same amount added each step, or is the amount multiplied by the same number?",
    "model_change": {
        "all": "Picture the new point pulling the line toward it, like a magnet.",
        "medium": "Multiplying every y-value by k is like changing the units of y: the whole line stretches by k.",
    },
    "doubling": "Doubling k times multiplies by 2^k, not by 2 × k.",
    "prob_counts": "Before you divide, say what the bottom is: every item that could be picked.",
    "table_prob": {
        "all": "No 'given that' or 'of the' means the whole table, so the bottom is the grand total.",
        "easy:missing": "Check: add your x to the other cells. You should get the grand total.",
    },
    "cond_prob": {
        "all": "Circle the group after 'given that' or 'of the.' Its total, and only its total, goes on the bottom.",
        "medium:closest": "Work out the fraction of the column total once; it is one number to compare every count "
        "with. A group's own total does not matter here.",
    },
    "prob_backward": "Check your count: divide it by the total and see if you get the probability back.",
    "sample_estimate": "Check the size of your answer: it should be about the same share of the whole group as the "
    "trait is of the sample.",
    "moe_conclusion": "Look for 'plausible' and the full range (estimate − margin to estimate + margin), about the "
    "same group that was sampled.",
    "plausible_range": "Write both ends before you look at the choices: estimate − margin and estimate + margin.",
    "sample_size_moe": "Bigger random sample, smaller margin of error; the estimate itself is not pushed either way.",
    "apply_group": "Read every limit in 'selected a random sample of ___' and keep all of them in your answer.",
    "sample_guarantee": "'Must be true' rules out anything exact beyond the sample. Look for statements about the "
    "sample itself or that use 'best estimate.'",
    "biased_sample": "Ask who could have been chosen. If some people could not, or chose themselves, the sample is "
    "biased; sample size is not the problem.",
    # --- Geometry and Trigonometry (meza_geometry.py): Area and volume
    "rect_measures": "Area is in square units; perimeter is in plain units. Check the units the question asks for.",
    "triangle_area": "No ½, no triangle: forgetting it doubles the area.",
    "triangle_perimeter": "Check that the answer is a single side, not the sum of two.",
    "two_rectangles": "Label the shared side on both rectangles before you divide.",
    "scale_factor": "Count the lengths being multiplied: one for perimeter, two for area, three for volume.",
    "similar_perimeter": "Match the side to its partner using the order of the letters (AB goes with DE).",
    "area_perimeter_expression": "Plug in a number for the letter (x = 1) and check the choice against the shape.",
    "circle_measures": "Read whether you have the radius or the diameter before you use a formula.",
    "circle_three_points": "Find the two points that are the ends of the diameter before you measure anything.",
    "cylinder_measures": "Halve a diameter before you square it.",
    "cone_volume": "A cone holds one third as much as a cylinder of the same size, so look for the ⅓.",
    "sphere_volume": "Cube the radius, not the diameter, and keep the 4/3.",
    "percent_radius_volume": "Change the radius, not the volume, by the percent.",
    "prism_measures": "Volume is in cubic units; surface area is in square units.",
    "cube_measures": "Find the edge first; every cube question runs through it.",
    "dimension_expression": "Check each choice: a volume needs three lengths multiplied, an area two.",
    "removed_area": "Subtract areas, not side lengths.",
    "similar_area": "Square the side factor for areas; don't just multiply by it.",
    "rect_percent_area": "Multiply the factors (1.1 × 1.1 = 1.21, a 21% increase); don't add the percents.",
    # --- Geometry and Trigonometry (meza_geometry.py): Lines, angles, and triangles
    "similarity_condition": "Check that the sides in the choice touch the equal angle and that their ratio matches.",
    "intersecting_lines": "Across: equal. Side by side: add to 180°.",
    "parallel_angles": "If the angles look the same size, they are equal; if one is acute and one obtuse, they add to 180°.",
    "triangle_angles": "After finding x, answer the question: is it asking for x or for an angle?",
    "similar_parts": "Write the matching pairs (A–D, B–E, C–F) before you use any number.",
    "congruent_angle": "Write the matches in order first; the letters may not be in alphabetical order.",
    "right_triangle_points": "Find angle A first; most of the other angles follow from it.",
    "parallel_triangles": "Use the whole side of the big triangle (AD + DB), not just the piece DB.",
    "must_be_true": "A statement that is always true can't prove anything.",
    "inner_triangle_angle": "Mark every angle you can find on the figure before you answer.",
    "pentagon_angles": "Interior angles of an n-sided polygon add to (n − 2) × 180°.",
    "square_triangles": "Label each corner triangle's angles: 90° and two angles that add to 90°.",
    "dilation_angle": "Scale factors change lengths, never angles.",
    "inner_pythagorean_area": "Know the common right triangles: 3-4-5, 5-12-13, 8-15-17, 7-24-25.",
    "proof_statement": "Ask of each choice: is it true no matter what? If so, it can't be the proof.",
    # --- Geometry and Trigonometry (meza_geometry.py): Right triangles and trigonometry
    "sine_side": "Label the sides from the angle named (opposite, adjacent, hypotenuse) before you use the ratio.",
    "trig_ratio": "SOH CAH TOA, from the angle the question names.",
    "pythagorean_side": "Square, add (or subtract), then take the square root; never add the sides themselves.",
    "isosceles_right": "45°-45°-90°: leg, leg, leg√2.",
    "special_angle_trig": "30°-60°-90°: short leg, short leg × √3, short leg × 2.",
    "cosine_side": "Check which side touches the angle: cosine uses the side next to it.",
    "nested_right_trig": "Find the angle's partner in the big triangle, then use the big triangle's sides.",
    "equilateral_height": "Height = (side × √3)/2; solve for the side, then multiply by 3 for the perimeter.",
    "hypotenuse_expression": "Plug in a number for x and check the choice with a real right triangle.",
    "radical_legs_hyp": "Square the whole leg, √ included: (3√2)² = 9 × 2 = 18.",
    "inscribed_rectangle": "A rectangle's diagonal inside a circle is always a diameter.",
    "pythagorean_square": "Read the last line: c² or c? The question decides whether you take the square root.",
    "similar_tangent": "Write the matches (A–D, B–E, C–F) before choosing sides; the scale factor never changes a tangent.",
    "hypotenuse_form": "Check your answer: square the form you wrote and compare it with leg² + leg².",
    "same_center_circle": "Find r, change r, square r, in that order. Never change r² directly.",
    "radius_diameter": "Quick check: the diameter is always the bigger one (in the same units).",
    "arc_circumference": "Set up a proportion: arc length over circumference = degrees over 360.",
    "circle_equation": "In Desmos, type the choices and check the center and the size.",
    "tangent_axis": "Graph the choices in Desmos and look for the circle that just touches the axis.",
    "diameter_endpoint": "Check: average P and Q, and you should get the center.",
    "general_form_constant": "Go in order: standard form, multiply out, move r² to the left. Then read off the letter.",
    "center_right_angle": "Two radii at a right angle make a 45°-45°-90° triangle, so AB = r√2.",
    "radius_from_equation": "Graph the equation in Desmos to check the size of the circle.",
    "shift_circle": "Check with the center, not the signs: write both centers and make sure the move matches.",
    "shift_resize_circle": "Cross out choices by center first, then check the right side: it must be the new radius squared.",
    "angle_radians": "Quick check: an angle under 90° is less than π/2 radians.",
    "two_diameters_arc": "Check: two small arcs plus two big arcs must add up to the circumference.",
    "angle_difference": "π radians is 180°, so you can swap 180° in for π and simplify.",
    "arc_fraction": "The denominator is 2r once the π cancels, not r.",
    "interior_point": "Graph the circle in Desmos and type in the points; zoom in on any point that looks close.",
    "trig_of_radians": "Desmos gives a decimal in radian mode; match it with the choices.",
    "angle_multiple_trig": "Check that your calculator is in radian mode before you take the sine, cosine, or tangent.",
    "radian_letter": "For π over a letter, the letter is 180 ÷ the degrees.",
    "circle_letter_constant": "Finish the problem: the last term is a number times the letter, so divide at the end.",
}


def _pick(table: dict, family: str, level: str, variant: str = "") -> str:
    v = table.get(family, "")
    if isinstance(v, dict):
        return v.get(f"{level}:{variant}") or v.get(level) or v.get("all") or next(iter(v.values()))
    return v


def goal(stem: str) -> str:
    """The golden rule: say exactly what the question asks for. Empty when the stem isn't a 'what is ...' question."""
    stem = re.sub(r"\s*Enter your answer [^?]*$", "", stem)  # a grid-in note after the question is not the question
    # Conditional probability: the group chosen from is half of what is asked, so the goal keeps it.
    m = re.search(r"Given that an? ([a-z ]+?) selected at random (.+?), what is the probability that (.+?)\?", stem)
    if m:
        return f"Find the probability that {m.group(3)}, given that the {m.group(1)} {m.group(2)}."
    m = re.search(r"[Oo]ne of the (.+?) is selected at random[,.] [Ww]hat is the probability that (.+?)\?", stem)
    if m:
        return f"Find the probability that {m.group(2)}, choosing only from the {m.group(1)}."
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
    m = re.search(
        rf"[Hh]ow many ([^?]+?) {aux} ((?:the |plant |tank |account )?[A-Za-z]+(?:'s [a-z]+| [A-Z])?) ([^?]+)\?", stem
    )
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
    idea = _pick(IDEAS, item.family, item.level, item.variant)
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
    tip = _pick(TIPS, item.family, item.level, item.variant)
    if tip:
        lines.append(f"Tip: {tip}")
    return "\n".join(lines)
